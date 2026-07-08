import os
from pathlib import Path
from dotenv import load_dotenv

# 从项目根目录加载 .env（而非依赖 CWD）
_project_root = Path(__file__).parent.parent
load_dotenv(_project_root / ".env")

class Config:
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
    DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD = os.environ["NEO4J_PASSWORD1"]  # 必须设置，不提供默认值
    JWT_SECRET = os.environ["JWT_SECRET"]  # 必须设置，不提供默认值
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000")
    DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))
    MAX_RETRIES = 3
    RETRY_BASE_DELAY = 2  # seconds, exponential backoff
    LLM_TEMPERATURE_ANALYSIS = 0.3   # Phase 1: low creativity, high precision
    LLM_TEMPERATURE_GENERATION = 0.7 # Phase 2: moderate creativity
    LLM_TEMPERATURE_REVIEW = 0.2     # Phase 3: low creativity, high consistency
    BATCH_MAX_CHARS = 20000  # 每批最大字符数，可按模型 context 大小调节
    LLM_MAX_TOKENS_ANALYSIS = 4096    # Phase 1: 分析类输出少
    LLM_MAX_TOKENS_GENERATION = 8192  # Phase 2/3: 生成类输出多
