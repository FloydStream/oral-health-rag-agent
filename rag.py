"""本地文本向量检索。优先使用 Chroma，缺少依赖时使用 SQLite 向量存储。"""
import json
import hashlib
import re
import sqlite3
from collections import Counter
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "index"
SOURCES = ROOT / "data" / "sources.json"

def tokens(text):
    """中文字符及相邻二元组，英文按词切分。"""
    parts = re.findall(r"[\u4e00-\u9fff]+|[a-z0-9]+", text.lower())
    out = []
    for part in parts:
        if "\u4e00" <= part[0] <= "\u9fff":
            out.extend(part)
            out.extend(part[i:i+2] for i in range(len(part)-1))
        else:
            out.append(part)
    return out

class LocalEmbedding:
    """基于 TF-IDF 和截断 SVD 的本地 LSA 文本向量模型。"""
    def fit(self, texts):
        counts = [Counter(tokens(t)) for t in texts]
        self.vocab = {t:i for i,t in enumerate(sorted(set().union(*(set(c) for c in counts))))}
        df = np.zeros(len(self.vocab))
        for c in counts:
            for t in c: df[self.vocab[t]] += 1
        self.idf = np.log((1+len(texts))/(1+df)) + 1
        matrix = self._tfidf(counts)
        _, _, vt = np.linalg.svd(matrix, full_matrices=False)
        self.components = vt[:min(16, len(vt))]
        return self.encode(texts)

    def _tfidf(self, counts):
        matrix = np.zeros((len(counts), len(self.vocab)), dtype=float)
        for i,c in enumerate(counts):
            for t,n in c.items():
                if t in self.vocab: matrix[i,self.vocab[t]] = (1+np.log(n))*self.idf[self.vocab[t]]
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        return matrix / np.maximum(norms, 1e-12)

    def encode(self, texts):
        v = self._tfidf([Counter(tokens(t)) for t in texts]) @ self.components.T
        return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)

    def save(self):
        INDEX.mkdir(exist_ok=True)
        (INDEX/"vocab.json").write_text(json.dumps(self.vocab, ensure_ascii=False), encoding="utf-8")
        np.savez(INDEX/"embedding.npz", idf=self.idf, components=self.components)

    @classmethod
    def load(cls):
        model = cls()
        model.vocab = json.loads((INDEX/"vocab.json").read_text(encoding="utf-8"))
        with np.load(INDEX/"embedding.npz") as f:
            model.idf, model.components = f["idf"], f["components"]
        return model

def load_sources():
    sources = json.loads(SOURCES.read_text(encoding="utf-8-sig"))
    unique, hashes = [], set()
    for source in sources:
        path = ROOT / "data" / "documents" / (source["id"] + ".txt")
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        if len(lines) < 3: raise ValueError("文档格式不完整：" + source["id"])
        text = re.sub(r"\s+", "", "".join(lines[2:])).strip()
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if digest in hashes: continue
        hashes.add(digest)
        unique.append(dict(source, summary=text))
    return unique

def chunks(source):
    sentences = re.split(r"(?<=[。！？])", source["summary"])
    sentences = [s for s in sentences if s.strip()]
    # 短资料保持完整，长资料按句切分。
    groups, current = [], ""
    for s in sentences:
        if len(current+s)>300 and current:
            groups.append(current); current=""
        current += s
    if current: groups.append(current)
    return [{"id":source["id"]+"_"+str(i), "document_id":source["id"],
             "title":source["title"], "section":source["section"],
             "url":source["url"], "publisher":source["publisher"], "text":s}
            for i,s in enumerate(groups)]

def build():
    records = [c for s in load_sources() for c in chunks(s)]
    if not records: raise ValueError("知识库为空")
    model = LocalEmbedding()
    vectors = model.fit([r["title"]+" "+r["text"] for r in records])
    model.save()
    (INDEX/"records.json").write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    # SQLite 保存真实向量，便于无 Chroma 环境的离线演示。
    with sqlite3.connect(INDEX/"vectors.sqlite3") as db:
        db.execute("CREATE TABLE IF NOT EXISTS vectors (id TEXT PRIMARY KEY, vector BLOB NOT NULL)")
        db.execute("DELETE FROM vectors")
        db.executemany("INSERT INTO vectors VALUES (?,?)", [(r["id"], v.astype("float64").tobytes()) for r,v in zip(records,vectors)])
    try:
        import chromadb
    except ImportError:
        (INDEX/"backend.txt").write_text("sqlite", encoding="utf-8")
    else:
        client = chromadb.PersistentClient(path=str(INDEX/"chroma"))
        try: client.delete_collection("oral_health")
        except Exception: pass
        col = client.create_collection("oral_health", metadata={"hnsw:space":"cosine"}, embedding_function=None)
        col.add(ids=[r["id"] for r in records], embeddings=vectors.tolist(),
                documents=[r["text"] for r in records])
        (INDEX/"backend.txt").write_text("chroma", encoding="utf-8")
    return len(records)

def search(query, top_k=5, threshold=0.25):
    if not (INDEX/"backend.txt").exists(): raise RuntimeError("请先运行 python build_kb.py")
    model = LocalEmbedding.load()
    expanded = re.sub(r"洗.{0,3}牙", "洁牙", query)
    for word, synonym in [("洗牙","洁牙 洁治 牙结石"),("牙套","正畸 牙齿矫正"),("假牙","义齿"),("蛀牙","龋齿")]:
        if word in expanded: expanded += " " + synonym
    if "洁牙" in expanded:
        expanded += " 洁治 专业清洁 牙结石 口腔卫生师"
    q = model.encode([expanded])[0]
    records = json.loads((INDEX/"records.json").read_text(encoding="utf-8"))
    lookup = {r["id"]:r for r in records}
    backend = (INDEX/"backend.txt").read_text(encoding="utf-8")
    candidate = min(max(top_k * 3, 40), len(records))
    if backend == "chroma":
        import chromadb
        col = chromadb.PersistentClient(path=str(INDEX/"chroma")).get_collection("oral_health", embedding_function=None)
        result = col.query(query_embeddings=[q.tolist()], n_results=candidate, include=["distances"])
        scores = [(i, 1-float(d)) for i,d in zip(result["ids"][0],result["distances"][0])]
    else:
        with sqlite3.connect(INDEX/"vectors.sqlite3") as db:
            scores = [(i,float(np.frombuffer(v,dtype="float64") @ q)) for i,v in db.execute("SELECT id, vector FROM vectors")]
        scores.sort(key=lambda x:x[1], reverse=True)
        scores = scores[:candidate]
    # 对明确的专业主题提高标题匹配优先级，相似度仍保留原始余弦值。
    topics = [("洁牙", ("洁治","专业清洁")), ("正畸", ("矫正","正畸")),
              ("牙线", ("清洁方法",)), ("牙龈", ("牙龈","龈炎"))]
    def priority(pair):
        i, score = pair
        title = lookup[i]["title"]
        bonus = sum((0.6 if key == "洁牙" else 0.3) for key, names in topics
                    if key in expanded and any(n in title for n in names))
        return score + bonus
    scores.sort(key=priority, reverse=True)
    # 避免仅凭常见汉字产生无关匹配。
    stop = {"什么","怎么","可以","需要","是否","多少","一次","问题","相关","如何","注意","一般","比较","时候"}
    terms = {t for t in tokens(expanded) if len(t)>1 and t not in stop}
    matches = [dict(lookup[i], similarity=round(s,4)) for i,s in scores
               if s>=threshold and terms.intersection(tokens(lookup[i]["title"]+" "+lookup[i]["text"]))]
    # 对明确主题优先保留直接相关资料，避免将弱相关片段交给生成模型。
    focus = ()
    if "洁牙" in expanded:
        focus = ("洁治", "专业清洁")
    elif "牙龈" in expanded:
        focus = ("牙龈", "龈炎", "牙周", "牙齿清洁", "口腔保健")
    if focus:
        focused = [m for m in matches if any(word in m["title"] for word in focus)]
        if focused:
            matches = focused
    return matches[:top_k]


