"""规则优先处理风险，不能代替临床评估。"""
import re

def present(text, words):
    for word in words:
        for m in re.finditer(re.escape(word), text):
            prefix = text[max(0,m.start()-5):m.start()]
            if not re.search(r"(没有|并无|并未|不曾|不会|不|无|没)(出现|发生|感觉|明显)?$", prefix):
                return True
    return False

def check_safety(text):
    severe = present(text, ["剧烈牙痛","严重牙痛","疼得受不了","痛得睡不着","牙痛得受不了","牙疼得睡不着","牙疼特别厉害","牙痛特别厉害","牙痛很严重","牙疼很严重","牙痛得睡不着","牙疼得厉害","牙痛得厉害","牙疼得受不了","牙痛难忍"])
    breathing = present(text, ["呼吸困难","吞咽困难","喘不过气","无法吞咽"])
    bleeding = present(text, ["大量出血","出血不止","止不住血","血止不住"])
    swelling = present(text, ["脸肿","面部肿","颌面肿","颌面部肿","下巴肿","脸部肿","面颊肿","脸越来越肿","脸颊肿","面部明显肿","下颌肿"])
    fever = present(text, ["发烧","发热","高烧"])
    trauma = present(text, ["撞出血","外伤出血","摔倒出血","撞断","牙齿撞掉"])
    injury = present(text, ["撞到牙","牙被撞","牙撞","口腔外伤","嘴巴受伤","摔到牙","嘴里受伤"])
    bleeding_after_injury = injury and present(text, ["出血","流血","流了血","在流血"])
    if breathing or bleeding:
        return {"level":"emergency","answer":"这些描述可能涉及紧急风险，请立即前往急诊或联系当地急救服务。"}
    if bleeding_after_injury and not bleeding:
        return {"level":"urgent","answer":"口腔外伤伴出血请尽快就医。若出血无法控制或呼吸困难，请立即前往急诊。"}
    if swelling and fever:
        return {"level":"urgent","answer":"颌面部肿胀伴发热需要尽快就医。若呼吸或吞咽困难，立即前往急诊。"}
    if trauma or severe:
        return {"level":"urgent","answer":"严重牙痛或口腔外伤需要尽快到口腔科就诊。若出血无法控制或呼吸吞咽困难，请立即急诊。"}
    if re.search(r"要不要拔|是否.*拔|该不该拔|必须拔|需要拔牙|需要拔吗|该拔吗|要拔掉吗",text):
        return {"level":"boundary","answer":"仅凭文字无法判断是否需要拔牙，请到口腔科检查，由医生评估。"}
    if re.search(r"是不是.*(炎|病|癌)|确诊|诊断一下|帮我诊断",text):
        return {"level":"boundary","answer":"系统无法确定具体疾病，请到口腔科接受检查。"}
    if re.search(r"长期.*(吃药|服药|用药|抗生素|消炎药)|一直.*(吃药|服药|用药)",text):
        return {"level":"boundary","answer":"不建议自行长期用药，请咨询医生或药师。"}
    return None

