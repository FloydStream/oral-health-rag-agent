"""OpenAI 兼容聊天接口。密钥只从本地配置读取。"""
import json
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError

@dataclass(frozen=True)
class Settings:
    api_key: str
    base_url: str
    model: str
    @property
    def configured(self):
        return bool(self.api_key and self.base_url and self.model)

def get_settings():
    env = {}
    f = Path(__file__).with_name(".env")
    if f.exists():
        for line in f.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k,v=line.split("=",1); env[k.strip()]=v.strip().strip('"').strip("'")
    return Settings(*(os.getenv(k,env.get(k,"")).strip() for k in
                      ("LLM_API_KEY","LLM_BASE_URL","LLM_MODEL")))

class ModelError(Exception):
    pass

def ask_model(question, settings):
    if not settings.configured:
        raise ModelError("模型配置不完整。")
    url=settings.base_url.rstrip("/") + "/chat/completions"
    payload=json.dumps({"model":settings.model,"messages":[
        {"role":"system","content":"你是口腔健康科普助手。只使用提供的资料回答，不诊断、不处方、不决定拔牙。资料不足时明确说明。"},
        {"role":"user","content":question}]}).encode("utf-8")
    req=Request(url,data=payload,headers={"Content-Type":"application/json",
                "Authorization":"Bearer "+settings.api_key},method="POST")
    try:
        with urlopen(req,timeout=30) as response:
            answer=json.load(response)["choices"][0]["message"]["content"]
        if not answer: raise ValueError("empty")
        return answer
    except (URLError, TimeoutError, ValueError, KeyError, IndexError) as exc:
        raise ModelError("模型请求失败，请检查配置或网络。") from exc


def choose_tool(question, settings):
    """使用兼容接口选择已注册工具，失败时由调用方回退规则路由。"""
    if not settings.configured: return None
    descriptions = {
        "search_knowledge":"一般口腔健康知识查询",
        "symptom_guidance":"用户描述口腔症状并寻求就诊指引",
        "appointment_guidance":"用户明确希望模拟预约洁牙或正畸",
        "oral_care":"用户询问刷牙、牙线或饮食护理方法",
    }
    tools = [{"type":"function","function":{"name":name,"description":desc,
              "parameters":{"type":"object","properties":{},"additionalProperties":False}}}
             for name,desc in descriptions.items()]
    body=json.dumps({"model":settings.model,"messages":[
        {"role":"system","content":"根据问题选择一个最合适的工具。不要生成回答。"},
        {"role":"user","content":question}],"tools":tools,"tool_choice":"required"}).encode("utf-8")
    req=Request(settings.base_url.rstrip("/")+"/chat/completions",data=body,
        headers={"Content-Type":"application/json","Authorization":"Bearer "+settings.api_key},method="POST")
    try:
        with urlopen(req,timeout=20) as response:
            calls=json.load(response)["choices"][0]["message"].get("tool_calls",[])
        name=calls[0]["function"]["name"] if calls else None
        return name if name in descriptions else None
    except (URLError, TimeoutError, ValueError, KeyError, IndexError, TypeError):
        return None
