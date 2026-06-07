"""简易速率限制 — 纯内存，零依赖"""
import time
import threading
from collections import defaultdict
from functools import wraps

from flask import request, jsonify, current_app

_rate_store: dict[str, list[float]] = defaultdict(list)
_rate_lock = threading.Lock()


def rate_limit(max_calls: int, per_seconds: float):
    """简易 IP 速率限制装饰器。超限返回 429。Flask TESTING 模式下自动跳过。"""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            # 测试模式下跳过限流
            try:
                if current_app.config.get("TESTING"):
                    return f(*args, **kwargs)
            except RuntimeError:
                pass  # 没有 app context 时继续限流

            key = f"ip:{request.remote_addr}"
            now = time.time()
            with _rate_lock:
                window = [t for t in _rate_store[key] if now - t < per_seconds]
                if len(window) >= max_calls:
                    return jsonify({"error": "请求过于频繁，请稍后再试"}), 429
                window.append(now)
                _rate_store[key] = window
            return f(*args, **kwargs)
        return decorated
    return decorator
