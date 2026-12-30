"""模型 API 配置与连接测试。"""
import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

load_dotenv(Path(__file__).with_name(".env"))

@dataclass(frozen=True)
class Settings:
    api_key: str
    base_url: str
    model: str

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.base_url and self.model)

def get_settings() -> Settings:
    return Settings(os.getenv("LLM_API_KEY", "").strip(),
                    os.getenv("LLM_BASE_URL", "").strip(),
                    os.getenv("LLM_MODEL", "").strip())

class ModelError(Exception):
    """向页面提供不包含密钥的错误信息。"""

def ask_model(question: str, settings: Settings) -> str:
    if not settings.configured:
        raise ModelError("模型配置不完整，请检查 .env。")
    # 第一天仅验证连接，禁止生成个体医疗判断。
    try:
        client = OpenAI(api_key=settings.api_key, base_url=settings.base_url,
                        timeout=30, max_retries=1)
        response = client.chat.completions.create(
            model=settings.model,
            messages=[
                {"role": "system", "content": "你正在进行课程项目的 API 连通性测试。仅做简短日常交流。当前尚未接入知识库，遇到医疗问题请提示咨询口腔医生，不提供诊断、用药或治疗建议。"},
                {"role": "user", "content": question}],
        )
        answer = response.choices[0].message.content
        if not answer:
            raise ModelError("模型返回了空内容。")
        return answer
    except OpenAIError as exc:
        raise ModelError("模型请求失败，请检查 API 地址、密钥、模型名称和网络。") from exc

