"""用虚构问题生成可复现的真实工具调用日志。"""
from agent import run
from project_logging import get_logger, log_result

if __name__ == "__main__":
    logger = get_logger()
    for question in ["最近刷牙牙龈出血怎么办", "多久洗一次牙", "我的牙要不要拔掉", "我想预约正畸"]:
        log_result(logger, run(question, use_model_routing=False))
