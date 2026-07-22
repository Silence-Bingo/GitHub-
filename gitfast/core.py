"""
GitFast 核心引擎
- 从多个源获取 GitHub 快速 IP（支持 24h 本地缓存）
- asyncio 并发测速筛选最优 IP
- 安全管理 hosts 文件（备份/写入/还原/校验）
"""

import asyncio
import datetime
import json
import logging
import os
import re
import shutil
import socket
import ssl
import subprocess
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

# ── 日志 ──────────────────────────────────────────────────────────
logger = logging.getLogger("gitfast.core")

# ── 常量 ──────────────────────────────────────────────────────────

# 需要加速的 GitHub 域名
GITHUB_DOMAINS = [
    "github.com",
    "github.global.ssl.fastly.net",
    "assets-cdn.github.com",
    "raw.githubusercontent.com",
    "gist.githubusercontent.com",
    "cloud.githubusercontent.com",
    "camo.githubusercontent.com",
    "favicons.githubusercontent.com",
    "desktop.githubusercontent.com",
    "objects.githubusercontent.com",
    "github.githubassets.com",
    "raw.github.com",
    "codeload.github.com",
]

# 默认备用 IP（GitHub520 项目常用）
FALLBACK_IPS = {
    "github.com": ["20.205.243.166", "140.82.121.3", "140.82.121.4"],
    "github.global.ssl.fastly.net": ["151.101.1.69", "151.101.65.69"],
    "assets-cdn.github.com": [
        "185.199.108.153", "185.199.109.153",
        "185.199.110.153", "185.199.111.153",
    ],
    "raw.githubusercontent.com": [
        "185.199.108.133", "185.199.109.133",
        "185.199.110.133", "185.199.111.133",
    ],
    "gist.githubusercontent.com": [
        "185.199.108.133", "185.199.109.133",
        "185.199.110.133", "185.199.111.133",
    ],
    "cloud.githubusercontent.com": ["185.199.108.133", "185.199.109.133"],
    "camo.githubusercontent.com": ["185.199.108.133", "185.199.109.133"],
    "favicons.githubusercontent.com": ["185.199.108.133", "185.199.109.133"],
    "desktop.githubusercontent.com": ["185.199.108.133"],
    "objects.githubusercontent.com": ["185.199.108.133"],
    "github.githubassets.com": ["185.199.108.133", "185.199.109.133"],
    "raw.github.com": ["20.205.243.166"],
    "codeload.github.com": ["20.205.243.166"],
}

# IP 源 URL
IP_SOURCES = [
    "https://raw.githubusercontent.com/521xueweihan/GitHub520/main/hosts",
    "https://gitlab.com/ineo6/hosts/-/raw/master/next-hosts",
    "https://cdn.jsdelivr.net/gh/521xueweihan/GitHub520@main/hosts",
    "https://ghproxy.com/https://raw.githubusercontent.com/521xueweihan/GitHub520/main/hosts",
]

# hosts 文件标记（用于安全识别和清理）
MARKER_START = "# >>> GitFast Accelerator START"
MARKER_END = "# <<< GitFast Accelerator END"

# Windows hosts 文件路径
HOSTS_PATH = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32" / "drivers" / "etc" / "hosts"

# 数据目录（用于备份等）
DATA_DIR = Path(os.environ.get("APPDATA", ".")) / "GitFast"

# IP 缓存文件 & 有效期（24 小时）
_CACHE_FILE = DATA_DIR / "ip_cache.json"
_CACHE_TTL_HOURS = 24

# 并发测速参数
_SPEED_TEST_TIMEOUT = 3.0          # 单个连接超时（秒）
_SPEED_TEST_CONCURRENCY = 50       # 最大并发连接数（信号量）


# ── 数据类 ────────────────────────────────────────────────────────

@dataclass
class SpeedResult:
    """IP 测速结果"""
    ip: str
    latency_ms: float  # 越小越好，-1 表示超时
    success: bool = False


@dataclass
class AccelerateResult:
    """加速操作结果"""
    success: bool
    message: str
    ip_map: dict = field(default_factory=dict)  # domain -> ip


# ── 核心引擎 ──────────────────────────────────────────────────────

class GitFastCore:
    """GitFast 核心引擎"""

    def __init__(self):
        self._ensure_data_dir()
        self._active = False

    @property
    def is_active(self) -> bool:
        """当前是否处于加速状态"""
        return self._active

    def _ensure_data_dir(self):
        """确保数据目录存在"""
        DATA_DIR.mkdir(parents=True, exist_ok=True)

    # ── IP 缓存（24h 本地缓存）────────────────────────────────────

    def _load_ip_cache(self) -> Optional[dict]:
        """
        加载本地 IP 缓存。
        返回 ip_map dict 若缓存有效（< 24h），否则返回 None。
        """
        if not _CACHE_FILE.exists():
            return None
        try:
            data = json.loads(_CACHE_FILE.read_text(encoding="utf-8"))
            cached_at = datetime.datetime.fromisoformat(data["cached_at"])
            age = datetime.datetime.now() - cached_at
            if age < datetime.timedelta(hours=_CACHE_TTL_HOURS):
                logger.info("使用本地 IP 缓存（%s 前写入，有效期 %dh）",
                            str(age).split(".")[0], _CACHE_TTL_HOURS)
                return data["ip_map"]
            else:
                logger.info("IP 缓存已过期（%s 前写入），将重新获取",
                            str(age).split(".")[0])
                return None
        except (json.JSONDecodeError, KeyError, ValueError) as exc:
            logger.warning("IP 缓存文件损坏，将重新获取: %s", exc)
            return None

    def _save_ip_cache(self, ip_map: dict) -> None:
        """将 ip_map 写入本地缓存"""
        try:
            payload = {
                "cached_at": datetime.datetime.now().isoformat(),
                "ip_map": ip_map,
            }
            _CACHE_FILE.write_text(json.dumps(payload, indent=2, ensure_ascii=False),
                                   encoding="utf-8")
            logger.info("IP 缓存已写入 %s", _CACHE_FILE)
        except OSError as exc:
            logger.warning("写入 IP 缓存失败: %s", exc)

    # ── IP 获取 ──────────────────────────────────────────────────

    def fetch_ips_from_sources(self, progress_callback=None) -> dict:
        """
        从多个在线源获取 GitHub 快速 IP 映射。
        优先使用 24h 内的本地缓存；缓存过期或不存在时才联网获取。
        返回: {domain: [ip1, ip2, ...]}
        """
        # 1. 尝试缓存
        cached = self._load_ip_cache()
        if cached:
            if progress_callback:
                progress_callback("使用本地 IP 缓存（24h 有效）", 50)
            return cached

        # 2. 缓存未命中 → 联网获取
        if progress_callback:
            progress_callback("正在联网获取 IP 数据...", 5)

        all_ips = {}  # domain -> set of ips
        successful_sources = 0

        for i, url in enumerate(IP_SOURCES):
            if progress_callback:
                progress_callback(
                    f"正在获取 IP 源 {i+1}/{len(IP_SOURCES)}...",
                    5 + (i / len(IP_SOURCES)) * 40,
                )
            try:
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                req = urllib.request.Request(url, headers={"User-Agent": "GitFast/1.0"})
                with urllib.request.urlopen(req, timeout=10, context=ctx) as resp:
                    content = resp.read().decode("utf-8", errors="ignore")
                    parsed = self._parse_hosts_content(content)
                    github_lower = {d.lower() for d in GITHUB_DOMAINS}
                    for domain, ips in parsed.items():
                        if domain in github_lower:
                            all_ips.setdefault(domain, set()).update(ips)
                    successful_sources += 1
                    logger.info("IP 源 %d/%d 获取成功: %s", i + 1, len(IP_SOURCES), url)
            except urllib.error.URLError as exc:
                logger.warning("IP 源 %d/%d 网络错误: %s — %s", i + 1, len(IP_SOURCES), url, exc)
            except TimeoutError:
                logger.warning("IP 源 %d/%d 超时: %s", i + 1, len(IP_SOURCES), url)
            except Exception as exc:
                logger.warning("IP 源 %d/%d 异常: %s — %s", i + 1, len(IP_SOURCES), url, exc)

        if successful_sources == 0:
            logger.error("所有 IP 源均获取失败")

        # 合并备用 IP
        for domain, ips in FALLBACK_IPS.items():
            if isinstance(ips, str):
                ips = [ips]
            all_ips.setdefault(domain.lower(), set()).update(ips)

        ip_map = {domain: list(ips) for domain, ips in all_ips.items()}

        # 3. 写入缓存（即使只有 fallback，也值得缓存）
        if ip_map:
            self._save_ip_cache(ip_map)

        return ip_map

    def _parse_hosts_content(self, content: str) -> dict:
        """解析 hosts 格式内容，返回 {domain: [ip]}"""
        result = {}
        for line in content.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) >= 2:
                ip = parts[0]
                if self._is_valid_ip(ip):
                    for domain in parts[1:]:
                        domain = domain.lower().strip()
                        if domain and not domain.startswith("#"):
                            result.setdefault(domain, []).append(ip)
        return result

    @staticmethod
    def _is_valid_ip(ip: str) -> bool:
        """验证 IP 地址格式"""
        try:
            socket.inet_aton(ip)
            return True
        except socket.error:
            return False

    # ── 异步 IP 测速 ─────────────────────────────────────────────

    @staticmethod
    async def _async_test_ip(
        ip: str,
        port: int = 443,
        timeout: float = _SPEED_TEST_TIMEOUT,
        sem: Optional[asyncio.Semaphore] = None,
    ) -> SpeedResult:
        """
        异步测试单个 IP 的 TCP 连接延迟。
        使用 asyncio.open_connection 替代阻塞 socket。
        """
        if sem:
            await sem.acquire()
        try:
            start = time.monotonic()
            # asyncio.open_connection 做 TCP 握手
            _, writer = await asyncio.wait_for(
                asyncio.open_connection(ip, port),
                timeout=timeout,
            )
            elapsed_ms = (time.monotonic() - start) * 1000
            writer.close()
            await writer.wait_closed()
            return SpeedResult(ip=ip, latency_ms=round(elapsed_ms, 1), success=True)
        except (asyncio.TimeoutError, OSError, ConnectionError) as exc:
            logger.debug("测速失败 %s: %s", ip, exc)
            return SpeedResult(ip=ip, latency_ms=-1, success=False)
        finally:
            if sem:
                sem.release()

    async def _async_find_best_ips(
        self,
        ip_map: dict,
        progress_callback=None,
    ) -> dict:
        """
        对每个域名的候选 IP 并发测速，选出最快的。
        所有 IP 并发测试（受信号量限制），大幅加速整体测速。
        返回: {domain: best_ip}
        """
        best_map = {}
        total = sum(len(ips) for ips in ip_map.values())
        tested = 0
        lock = asyncio.Lock()
        sem = asyncio.Semaphore(_SPEED_TEST_CONCURRENCY)

        async def _test_one(domain: str, ip: str) -> SpeedResult:
            nonlocal tested
            result = await self._async_test_ip(ip, sem=sem)
            async with lock:
                tested += 1
                if progress_callback:
                    progress_callback(
                        f"测速 [{tested}/{total}] {domain} → {ip}",
                        50 + (tested / max(total, 1)) * 45,
                    )
            return result

        # 按域名分组并发
        for domain, ips in ip_map.items():
            tasks = [_test_one(domain, ip) for ip in ips]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            best_ip = None
            best_latency = float("inf")
            for r in results:
                if isinstance(r, Exception):
                    logger.debug("测速任务异常: %s", r)
                    continue
                if r.success and r.latency_ms < best_latency:
                    best_latency = r.latency_ms
                    best_ip = r.ip

            if best_ip:
                best_map[domain] = best_ip
                logger.info("域名 %s 最优 IP: %s (%.1fms)", domain, best_ip, best_latency)
            elif ips:
                best_map[domain] = ips[0]  # 全部超时则用第一个备用
                logger.warning("域名 %s 所有 IP 测速失败，使用备用: %s", domain, ips[0])

        return best_map

    def find_best_ips(self, ip_map: dict, progress_callback=None) -> dict:
        """
        对每个域名的候选 IP 测速，选出最快的（同步包装）。
        内部使用 asyncio 并发测速，对外保持同步接口兼容 QThread 调用。
        返回: {domain: best_ip}
        """
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            # 如果已在事件循环中（理论上 QThread 不会），用 nest_asyncio 兼容
            import nest_asyncio
            nest_asyncio.apply()
            return loop.run_until_complete(
                self._async_find_best_ips(ip_map, progress_callback)
            )
        else:
            return asyncio.run(
                self._async_find_best_ips(ip_map, progress_callback)
            )

    # ── hosts 文件管理 ────────────────────────────────────────────

    def backup_hosts(self) -> Optional[Path]:
        """备份 hosts 文件，返回备份路径"""
        try:
            if not HOSTS_PATH.exists():
                return None
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = DATA_DIR / f"hosts_backup_{timestamp}"
            shutil.copy2(HOSTS_PATH, backup_path)
            logger.info("hosts 文件已备份至 %s", backup_path)
            return backup_path
        except PermissionError:
            raise RuntimeError("没有权限备份 hosts 文件，请以管理员身份运行")
        except OSError as exc:
            raise RuntimeError(f"备份 hosts 文件失败: {exc}")

    def read_hosts(self) -> str:
        """读取当前 hosts 文件内容"""
        try:
            return HOSTS_PATH.read_text(encoding="utf-8", errors="ignore")
        except PermissionError:
            raise RuntimeError("没有权限读取 hosts 文件，请以管理员身份运行")
        except OSError as exc:
            raise RuntimeError(f"读取 hosts 文件失败: {exc}")

    def write_hosts(self, ip_map: dict) -> None:
        """
        将加速 IP 写入 hosts 文件
        会先清除旧的 GitFast 记录，再写入新记录
        """
        try:
            # 读取现有内容
            existing = ""
            if HOSTS_PATH.exists():
                existing = HOSTS_PATH.read_text(encoding="utf-8", errors="ignore")

            # 清除旧的 GitFast 记录
            cleaned = self._remove_gitfast_section(existing)

            # 构建新记录
            new_section = self._build_hosts_section(ip_map)

            # 合并
            final_content = cleaned.rstrip() + "\n\n" + new_section + "\n"

            # 写入
            HOSTS_PATH.write_text(final_content, encoding="utf-8")
            logger.info("hosts 文件已写入 %d 条加速记录", len(ip_map))

            # 刷新 DNS 缓存
            self._flush_dns()

        except PermissionError:
            raise RuntimeError("没有权限写入 hosts 文件，请以管理员身份运行")
        except OSError as exc:
            raise RuntimeError(f"写入 hosts 文件失败: {exc}")

    def remove_acceleration(self) -> None:
        """从 hosts 文件中移除加速记录"""
        try:
            if not HOSTS_PATH.exists():
                return
            existing = HOSTS_PATH.read_text(encoding="utf-8", errors="ignore")
            cleaned = self._remove_gitfast_section(existing)
            HOSTS_PATH.write_text(cleaned, encoding="utf-8")
            logger.info("hosts 文件中的加速记录已移除")
            self._flush_dns()
        except PermissionError:
            raise RuntimeError("没有权限修改 hosts 文件，请以管理员身份运行")
        except OSError as exc:
            raise RuntimeError(f"移除加速记录失败: {exc}")

    def _remove_gitfast_section(self, content: str) -> str:
        """从 hosts 内容中移除 GitFast 添加的部分"""
        lines = content.splitlines()
        result = []
        in_section = False
        for line in lines:
            if MARKER_START in line:
                in_section = True
                continue
            if MARKER_END in line:
                in_section = False
                continue
            if not in_section:
                result.append(line)
        # 清除多余空行
        text = "\n".join(result)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text

    def _build_hosts_section(self, ip_map: dict) -> str:
        """构建 GitFast hosts 段落"""
        lines = [
            MARKER_START,
            f"# GitFast - GitHub Accelerator (自动更新于 {datetime.datetime.now():%Y-%m-%d %H:%M:%S})",
            "# 请勿手动修改此区域",
            "",
        ]
        for domain, ip in sorted(ip_map.items()):
            lines.append(f"{ip}\t{domain}")
        lines.append("")
        lines.append(MARKER_END)
        return "\n".join(lines)

    @staticmethod
    def _flush_dns():
        """刷新 DNS 缓存（Windows）"""
        try:
            subprocess.run(
                ["ipconfig", "/flushdns"],
                capture_output=True,
                timeout=10,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            )
            logger.info("DNS 缓存已刷新")
        except FileNotFoundError:
            logger.debug("ipconfig 不可用（非 Windows 系统），跳过 DNS 刷新")
        except subprocess.TimeoutExpired:
            logger.warning("刷新 DNS 缓存超时")
        except Exception as exc:
            logger.debug("刷新 DNS 缓存失败（可忽略）: %s", exc)

    # ── 一键操作 ──────────────────────────────────────────────────

    def start_acceleration(self, progress_callback=None) -> AccelerateResult:
        """
        一键开始加速
        1. 备份 hosts
        2. 获取在线 IP（优先 24h 本地缓存）
        3. 并发测速选优
        4. 写入 hosts
        """
        try:
            # 1. 备份
            if progress_callback:
                progress_callback("备份 hosts 文件...", 5)
            backup_path = self.backup_hosts()

            # 2. 获取 IP（带缓存）
            if progress_callback:
                progress_callback("获取 GitHub 快速节点...", 10)
            ip_map = self.fetch_ips_from_sources(progress_callback)

            if not ip_map:
                return AccelerateResult(
                    success=False,
                    message="无法获取 GitHub IP 数据，请检查网络连接",
                )

            # 3. 并发测速
            if progress_callback:
                progress_callback("并发测速中...", 50)
            best_ips = self.find_best_ips(ip_map, progress_callback)

            if not best_ips:
                return AccelerateResult(
                    success=False,
                    message="所有 IP 测速失败，请检查网络连接",
                )

            # 4. 写入 hosts
            if progress_callback:
                progress_callback("写入 hosts 文件...", 95)
            self.write_hosts(best_ips)

            self._active = True

            # 保存当前加速状态
            self._save_state(best_ips)

            backup_msg = f"（已备份至 {backup_path.name}）" if backup_path else ""
            return AccelerateResult(
                success=True,
                message=f"加速已开启！优化了 {len(best_ips)} 个域名 {backup_msg}",
                ip_map=best_ips,
            )

        except RuntimeError as exc:
            logger.error("加速操作失败: %s", exc)
            return AccelerateResult(success=False, message=str(exc))
        except Exception as exc:
            logger.exception("加速操作遇到未知错误")
            return AccelerateResult(success=False, message=f"未知错误: {exc}")

    def stop_acceleration(self) -> AccelerateResult:
        """一键停止加速"""
        try:
            self.remove_acceleration()
            self._active = False
            self._clear_state()
            return AccelerateResult(success=True, message="加速已停止，hosts 文件已恢复")
        except RuntimeError as exc:
            logger.error("停止加速失败: %s", exc)
            return AccelerateResult(success=False, message=str(exc))
        except Exception as exc:
            logger.exception("停止加速遇到未知错误")
            return AccelerateResult(success=False, message=f"未知错误: {exc}")

    def update_acceleration(self, progress_callback=None) -> AccelerateResult:
        """
        更新加速 IP（不清除 hosts 标记，仅更新 IP）
        用于定时自动更新场景
        """
        try:
            if not self._active:
                return AccelerateResult(success=False, message="加速未启用，无需更新")

            # 1. 获取最新 IP（强制刷新缓存）
            if progress_callback:
                progress_callback("正在获取最新 IP 数据...", 10)

            # 清除缓存，强制联网获取
            if _CACHE_FILE.exists():
                _CACHE_FILE.unlink()

            ip_map = self.fetch_ips_from_sources(progress_callback)

            if not ip_map:
                return AccelerateResult(
                    success=False,
                    message="无法获取最新 IP 数据，请检查网络连接",
                )

            # 2. 并发测速
            if progress_callback:
                progress_callback("测速选优中...", 50)
            best_ips = self.find_best_ips(ip_map, progress_callback)

            if not best_ips:
                return AccelerateResult(
                    success=False,
                    message="所有 IP 测速失败，请检查网络连接",
                )

            # 3. 更新 hosts
            if progress_callback:
                progress_callback("更新 hosts 文件...", 90)
            self.write_hosts(best_ips)

            # 4. 保存状态
            self._save_state(best_ips)

            if progress_callback:
                progress_callback("更新完成！", 100)

            return AccelerateResult(
                success=True,
                message=f"IP 已更新！优化了 {len(best_ips)} 个域名",
                ip_map=best_ips,
            )

        except RuntimeError as exc:
            logger.error("更新加速失败: %s", exc)
            return AccelerateResult(success=False, message=str(exc))
        except Exception as exc:
            logger.exception("更新加速遇到未知错误")
            return AccelerateResult(success=False, message=f"未知错误: {exc}")

    def restore_backup(self, backup_path: Path) -> AccelerateResult:
        """从备份还原 hosts 文件"""
        try:
            if not backup_path.exists():
                return AccelerateResult(success=False, message="备份文件不存在")
            shutil.copy2(backup_path, HOSTS_PATH)
            self._flush_dns()
            self._active = False
            self._clear_state()
            logger.info("已从备份 %s 还原 hosts 文件", backup_path.name)
            return AccelerateResult(success=True, message=f"已从备份 {backup_path.name} 还原")
        except PermissionError:
            return AccelerateResult(success=False, message="没有权限还原 hosts 文件，请以管理员身份运行")
        except OSError as exc:
            return AccelerateResult(success=False, message=f"还原失败: {exc}")

    # ── 状态持久化 ────────────────────────────────────────────────

    def _save_state(self, ip_map: dict):
        """保存加速状态"""
        try:
            state = {
                "active": True,
                "ip_map": ip_map,
                "timestamp": datetime.datetime.now().isoformat(),
            }
            state_file = DATA_DIR / "state.json"
            state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")
        except OSError as exc:
            logger.warning("保存加速状态失败: %s", exc)

    def _clear_state(self):
        """清除加速状态"""
        try:
            state_file = DATA_DIR / "state.json"
            if state_file.exists():
                state_file.unlink()
        except OSError as exc:
            logger.warning("清除加速状态失败: %s", exc)

    def load_state(self) -> Optional[dict]:
        """加载上次的加速状态"""
        state_file = DATA_DIR / "state.json"
        if state_file.exists():
            try:
                state = json.loads(state_file.read_text(encoding="utf-8"))
                self._active = state.get("active", False)
                return state
            except (json.JSONDecodeError, KeyError) as exc:
                logger.warning("加速状态文件损坏: %s", exc)
            except OSError as exc:
                logger.warning("读取加速状态失败: %s", exc)
        return None

    def list_backups(self) -> list:
        """列出所有备份文件"""
        backups = sorted(DATA_DIR.glob("hosts_backup_*"), reverse=True)
        return backups
