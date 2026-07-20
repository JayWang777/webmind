"""知识库文档生成器 —— 确定性生成多源企业知识库文档

为 WebMind 评测提供 ~800 chunk 的干扰文档源。
四类文档：AI 行业研报、产品技术文档、技术博客、企业制度。
固定 seed，可复现，不碰互联网。
"""

import hashlib
import os
import random
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).parent
KB_DIR = BASE_DIR / "knowledge_base"
random.seed(42)
FILES_CREATED = 0


def _seed_from_name(name: str):
    h = hashlib.md5(name.encode()).hexdigest()
    random.seed(int(h[:8], 16))


def _write_file(path: Path, content: str):
    global FILES_CREATED
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")
    FILES_CREATED += 1


# ============================================================
# 域 A: AI 行业研报 (20篇)
# ============================================================
AI_INDUSTRY = []
for i in range(1, 21):
    year_vals = [2024, 2025, 2026]
    yr = year_vals[(i - 1) // 7]
    qt = (i % 4) + 1
    companies = [
        "智谱",
        "百度",
        "阿里巴巴",
        "字节跳动",
        "腾讯",
        "华为",
        "科大讯飞",
        "商汤科技",
        "百川智能",
        "月之暗面",
        "MiniMax",
        "零一万物",
        "面壁智能",
        "昆仑万维",
    ]
    focus = companies[(i - 1) % len(companies)]
    topics = [
        f"大模型行业竞争格局分析 -- {focus} 战略布局",
        "AI 基础设施市场规模与增长趋势",
        "企业级 RAG 技术落地现状与挑战",
        "多模态大模型发展路线图",
        "AI 芯片与算力市场供需分析",
        "开源 vs 闭源大模型生态对比研究",
        "AI Agent 商业化路径",
        "大模型安全与对齐技术产业实践调研",
        "AI 编程助手市场格局分析",
        "垂直行业大模型应用渗透率",
        "大模型训练成本趋势分析",
        "AI 数据飞轮: 高质量数据供给",
        "LLMOps 工具链成熟度评估",
        "大模型推理优化技术综述",
        "AI 视频生成技术现状与产业影响",
        "智能客服系统升级路线",
        "AI 搜索技术与传统搜索的融合趋势",
        "端侧大模型部署方案",
        "大模型评估基准体系",
        "AI 产业政策与监管动态年度盘点",
    ]
    topic = topics[(i - 1) % len(topics)]
    revs = sorted([random.randint(100, 10000) * 10000 for _ in range(3)], reverse=True)

    content = f"""# {topic}

## 概述

{yr}年Q{qt}，**{focus}** 在 AI 领域的营收规模达到 **{revs[0]:,}万元**，同比增长 **{random.randint(20, 120)}%**。本报告从市场格局、技术趋势、竞争态势三个维度进行深入分析。

## 市场格局

当前大模型市场呈现"**三梯队**"格局: 第一梯队为互联网巨头(百度/阿里/腾讯/华为)，凭借云计算生态和资金优势构建全栈能力; 第二梯队为创业独角兽({focus})，聚焦模型创新和垂直场景; 第三梯队为学术机构和中小团队，主要集中在开源社区和细分赛道。

据统计，{yr}年全球大模型市场规模达到 **{random.randint(300, 500)}亿美元**，中国市场占比约 **{random.randint(15, 35)}%**。预计到 {yr + 2} 年，中国企业级 AI 市场规模将突破 **{random.randint(3000, 5000)}亿元人民币**。

### 关键玩家分析

**{focus}** 在以下方面具有显著优势:

1. **技术积累**: 团队规模约 **{random.randint(500, 5000)}人**，算法研究人员占比 **{random.randint(30, 60)}%**，累计专利申请 **{random.randint(200, 2000)}件**
2. **产品布局**: 已发布 **{random.randint(3, 15)}款** 大模型产品，覆盖文本/代码/图像/语音等多模态场景
3. **商业化进展**: {yr}年企业客户数达 **{random.randint(500, 10000)}家**

## 技术趋势

### 多模态融合

大模型正从单一文本模态向"文本 + 图像 + 音频 + 视频"的多模态融合方向发展。{yr}年发布的多个多模态模型在视觉理解任务上已达到甚至超越人类基线。

### RAG 技术演进

**检索增强生成 (RAG)** 已成为企业级大模型应用的主流架构。主要技术趋势包括:

- **混合检索**: 向量检索 + 关键词检索 + 知识图谱的融合
- **智能切片**: 基于文档结构和语义的动态切片策略
- **多跳推理**: 复杂问题拆解为多步检索 + 推理
- **Agent 化**: 从单轮检索向多轮自主规划演进

### 推理效率

推理成本仍是制约大规模应用的关键瓶颈。当前主流优化方向包括:

- **模型量化**: INT4/INT8 量化使推理显存降低 4-8 倍
- **投机解码**: 将推理速度提升 2-3 倍
- **KV Cache 优化**: 长文本场景下显存占用降低 60%
- **MoE 架构**: 稀疏激活机制显著降低计算量

## 竞争态势

**{focus}** 在 {["技术研发", "市场渠道", "品牌影响力", "数据积累", "生态建设", "人才储备"][i % 6]} 方面具备领先优势。

**风险与挑战**:
1. **同质化竞争**: 主流模型在通用能力上差距缩小
2. **商业化压力**: 训练和推理成本居高不下
3. **合规风险**: AI 监管政策趋严

## 结论

AI 产业正处于"技术成熟 + 商业验证"的关键转折期。

---
*报告日期: {yr}年{["六", "七", "八", "九", "十", "十一", "十二"][qt * 2 - 2]}月*
*分析师: WebMind Research*
"""
    AI_INDUSTRY.append((f"ai_industry/report_{i:02d}.md", content))


# ============================================================
# 域 B: 技术产品文档 (20篇)
# ============================================================
TECH_PRODUCT = []
components = [
    "WebMind RAG Pipeline",
    "DeepSearch 混合检索引擎",
    "KnowledgeLake 知识库平台",
    "ContextFlow 上下文管理服务",
    "Embedding Gateway 向量化网关",
    "ReRank Service 重排服务",
    "QueryRouter 查询路由",
    "DocParser 文档解析服务",
    "CacheLayer 缓存中间件",
    "Monitoring Stack 监控栈",
    "AuthGuard 鉴权服务",
    "RateLimiter 流量控制",
    "BatchProcessor 批量处理引擎",
    "StreamManager 流式管理",
    "IndexBuilder 索引构建器",
]
for i in range(1, 21):
    comp = components[(i - 1) % len(components)]
    name = f"tech_product/doc_{i:02d}_{comp.lower().replace(' ', '_')}.md"
    vmaj = random.randint(1, 4)
    vmin = random.randint(0, 9)
    n_replicas = random.randint(3, 10)
    qps = random.randint(100, 2000)
    latency_p99 = random.randint(50, 500)

    content = f"""# {comp} -- 架构设计文档

## 文档信息

| 字段 | 值 |
|------|-----|
| **文档编号** | AD-{5000 + i} |
| **版本** | v{vmaj}.{vmin}.0 |
| **状态** | {"已审批" if vmin >= 1 else "草稿"} |
| **创建日期** | 2026-{random.randint(1, 6):02d}-{random.randint(1, 28):02d} |

## 背景与目标

**{comp}** 当前面临以下核心挑战:

1. **吞吐量瓶颈**: 单节点最大承载 **{qps} QPS**，已接近峰值
2. **延迟要求**: P99 延迟需要控制在 **{latency_p99}ms** 以内
3. **可用性目标**: 服务可用性需达到 **99.{random.randint(5, 9)}%**
4. **数据一致性**: 在多副本场景下保证最终一致性

## 架构设计

系统采用**分层架构 + 事件驱动**的混合模式，主要分为四层:

### 接入层 (Gateway Layer)

负责流量入口管理，包括 API 网关、负载均衡、限流熔断和身份认证。

### 业务层 (Service Layer)

采用微服务架构，各服务通过 gRPC 或异步消息通信:

| 服务名 | 职责 | 实例数 | 关键依赖 |
|--------|------|--------|---------|
| {comp}-service | 核心业务处理 | {n_replicas} | MySQL / Redis |
| parser-svc | 文档解析 | {random.randint(2, 8)} | 本地文件系统 |
| embedding-svc | 向量化 | {random.randint(3, 12)} | GPU 集群 |
| retrieval-svc | 检索服务 | {random.randint(4, 16)} | ChromaDB / ES |

### 数据层 (Data Layer)

采用混合存储方案:

- **关系型数据库**: MySQL 8.0 集群，{random.randint(3, 8)} 节点
- **缓存层**: Redis Cluster，{random.randint(3, 10)} 分片
- **向量数据库**: ChromaDB，{random.randint(2, 6)} 副本
- **搜索引擎**: Elasticsearch，关键词检索
- **对象存储**: MinIO，存储原始文档

### 监控层 (Observability)

使用 Prometheus + Grafana + ELK 构建全栈可观测性。

## 关键技术决策

### 向量数据库选择

选择 ChromaDB 作为向量数据库:
- 嵌入式部署，零运维成本
- 适合中等规模(小于 100 万向量)
- 后续可通过 IndexBuilder 实现数据迁移

### 混合检索策略

采用**向量检索 + BM25 关键词检索 + RRF 融合**的三层策略:
1. 向量检索: 使用 bge-large-zh 模型，检索 top-{random.randint(20, 50)}
2. BM25 检索: 基于 Elasticsearch 全文索引，检索 top-{random.randint(20, 50)}
3. RRF 融合: 使用 Reciprocal Rank Fusion 算法合并
4. 重排: 使用 bge-reranker-large 精排输出 top-3

### 文档切片策略

采用以下策略: default_size=512, overlap=64, heading_aware=true, code_blocks=keep_together, tables=keep_together.

## 接口规范

| 方法 | 路径 | 说明 | 限流 |
|------|------|------|------|
| POST | /api/v{vmaj}/search | 混合检索 | {random.randint(100, 500)}/min |
| POST | /api/v{vmaj}/chat | 对话问答 | {random.randint(50, 200)}/min |
| POST | /api/v{vmaj}/ingest | 文档入库 | {random.randint(20, 100)}/min |

## 运维监控

| 指标 | 目标 | 告警阈值 |
|------|------|---------|
| P99 延迟 | < {latency_p99}ms | > {latency_p99 * 2}ms |
| 错误率 | < 0.{random.randint(1, 5)}% | > 1% |
| 吞吐量 | > {qps} QPS | < 100 QPS |

---
*本文档由 WebMind 技术委员会审批生效*
"""
    TECH_PRODUCT.append((name, content))


# ============================================================
# 域 C: 技术博客 (20篇)
# 注意: 使用 %s 格式化而非 f-string，避免代码块中 {} 冲突
# ============================================================
TECH_BLOG = []

_BLOG_CONTENT = """# %(title)s

> **作者**: %(author)s | **发表日期**: 2026-%(month)02d-%(day)02d | **阅读时间**: %(read)d 分钟

---

## 背景

在构建企业级知识库问答系统的过程中，%(dims)s 是最关键的考量维度。

%(opener)s

## 核心要点

### 1. 技术选型考量

在构建 %(sys_type)s 时，技术选型需要权衡: %(selection_tip)s

### 2. 实践中的关键经验

以下是在实际项目中总结的核心经验:

1. %(lesson1)s
2. %(lesson2)s
3. %(lesson3)s

### 3. 效果对比

在内部测试集上的效果数据:

| 方案 | Hit@5 | MRR@10 | P99 延迟 |
|------|-------|--------|---------|
| 纯向量 | %(v_hit)d%% | %(v_mrr)d%% | %(v_lat)dms |
| 纯 BM25 | %(b_hit)d%% | %(b_mrr)d%% | **%(b_lat)dms** |
| 混合 (RRF) | %(r_hit)d%% | %(r_mrr)d%% | %(r_lat)dms |
| 混合 + Rerank | **%(rr_hit)d%%** | **%(rr_mrr)d%%** | %(rr_lat)dms |

## 总结

%(summary)s

---
*本文为技术实践总结*
"""

L1 = [
    "不要相信 PDF 提取的文本顺序，表格和分栏会导致内容错乱。",
    "Embedding 必须加 instruction 前缀，否则 query 和 passage 的语义空间不对齐。",
    "Rerank 不是万能的，如果 top-20 候选里没有正确答案，rerank 也救不了。",
    "缓存要设计失效策略，文档更新后缓存需要重新验证。",
    "多轮对话中的 Query 改写至关重要，指代消解能大幅提升召回。",
    "向量检索在高频词上存在偏差。",
    "RRF 的 k 参数对排名平滑度影响很大。",
]
L2 = [
    "切片策略应感知文档结构，代码块和表格需要整体保留。",
    "日志中最关键的字段是 request_id、retrieval_latency 和 tokens_used。",
    "冷启动阶段可用 LLM 生成合成问答对来评估检索质量。",
    "异常高分文档会压制 RRF 融合后的其余候选，需要做分值归一化。",
    "企业级 RAG 必须有权限过滤层，按角色做 metadata 过滤。",
    "用户真实查询数据和合成数据混合训练效果最好。",
    "缓存分三层: Embedding 缓存、检索缓存、LLM 回答缓存。",
]
L3 = [
    "流式输出的用户体验优于非流式，SSE + 前端打字机是标配。",
    "文档更新后需要重建索引才能反映变更。",
    "检索的召回率天花板由切片质量决定。",
    "评测体系必须在系统上线前搭建好。",
    "小模型在垂直场景下可能比大模型更实用。",
    "API 重试策略需要配合指数退避和熔断机制。",
]
SUMMARIES = [
    "混合检索 + Rerank 是当前企业级 RAG 系统的最佳实践组合。",
    "没有银弹，不同场景需要不同策略，关键是建立评测体系来量化决策。",
    "RAG 系统的天花板不在模型，而在数据质量和检索策略。",
    "缓存和监控比模型选型更影响用户体验。",
    "工程化的 RAG 系统需要端到端的可观测性。",
]

BLOG_TOPICS = [
    (
        "RAG 系统从零到一: 踩过的六个坑",
        "RAG 的核心思想是将检索与生成分离，让 LLM 仅关注答案合成而非知识记忆。",
    ),
    ("BM25 vs 向量检索: 谁更适合企业知识库", "BM25 在专有名词匹配上远优于向量检索。"),
    (
        "Chunk 策略深度调优: 从固定长度到语义边界",
        "文档切分如果破坏了段落语义，检索到的 chunk 就会缺乏上下文。",
    ),
    ("Embedding 模型选型指南", "bge-large-zh-v1.5 在中文知识库上综合性价比最高。"),
    (
        "RRF 和 Rerank: 为什么先融合再重排效果更好",
        "RRF 融合的关键参数 k 值决定了排序的平滑度。",
    ),
    (
        "大模型 API 调用: 重试策略与退避算法实战",
        "重试策略需要指数退避和熔断机制同时使用。",
    ),
    (
        "多轮对话中的 Query 改写: 指代消解与意图补全",
        "Query 改写分三步: 指代消解、意图补全、问题精简。",
    ),
    (
        "向量数据库选型: ChromaDB vs Milvus vs Qdrant",
        "ChromaDB 适合中小规模，Milvus 适合大规模分布式场景。",
    ),
    (
        "生产环境 RAG 系统的监控与可观测性建设",
        "可观测性建设应覆盖检索、生成和缓存三个环节。",
    ),
    (
        "文档解析血泪史: 从 PDF 表格到 Markdown 的失真",
        "PDF 表格提取是文档解析中最容易出问题的环节。",
    ),
    ("缓存策略在 RAG 系统中的三层设计", "不同层的缓存应有不同的过期策略。"),
    ("RAG 系统的端到端评测方法论", "评测应包括检索质量和生成质量两个层面。"),
    (
        "HyDE 技术: 让检索更懂你的隐式需求",
        "HyDE 通过让 LLM 生成假设文档来提升检索语义对齐。",
    ),
    (
        "Agent 与 RAG 的边界: 什么场景用哪个",
        "简单问答用 RAG 性价比高，复杂多步推理才需要 Agent。",
    ),
    ("bge-reranker 在中文场景下的实战调优", "Reranker 的选择直接影响最终排序质量。"),
    ("混合检索参数调优: k 值、权重与融合策略", "融合策略的参数需要根据业务场景调优。"),
    (
        "大模型上下文窗口扩展: RAG 还有必要吗",
        "即使上下文窗口扩展到百万级别，RAG 在成本和可控性上仍有优势。",
    ),
    (
        "知识库冷启动: 从 0 到 1000 条数据的经验",
        "冷启动阶段最重要的事情是先搭建评测体系。",
    ),
    (
        "LLM 幻觉检测: RAG 系统的护卫舰",
        "幻觉检测需要结合上下文一致性和事实核验两种方法。",
    ),
    ("异步流式问答架构设计与实践", "异步流式架构的核心是分解和协调。"),
]

for i, (title, opener) in enumerate(BLOG_TOPICS, 1):
    slug = title.split(":")[0].replace(" ", "_").lower()
    name = f"tech_blog/blog_{i:02d}_{slug}.md"
    content = _BLOG_CONTENT % {
        "title": title,
        "author": random.choice(
            ["张伟", "刘淼", "陈宇", "王静", "李浩", "赵欣", "孙鹏"]
        ),
        "month": random.randint(1, 6),
        "day": random.randint(1, 28),
        "read": random.randint(5, 20),
        "dims": "、".join(
            random.sample(
                [
                    "检索准确性",
                    "文档解析质量",
                    "系统延迟",
                    "缓存策略",
                    "评测体系",
                    "冷启动策略",
                    "多轮对话",
                ],
                3,
            )
        ),
        "opener": opener,
        "sys_type": random.choice(["RAG 系统", "知识库平台", "问答引擎"]),
        "selection_tip": random.choice(
            [
                "检索质量优先选 Hybrid，运维简洁选纯向量，成本敏感选 BM25。",
                "没有银弹，评测数据决定选型。",
                "混合检索综合效果最好但运维成本最高。",
            ]
        ),
        "lesson1": random.choice(L1),
        "lesson2": random.choice(L2),
        "lesson3": random.choice(L3),
        "v_hit": random.randint(70, 82),
        "v_mrr": random.randint(60, 75),
        "v_lat": random.randint(100, 300),
        "b_hit": random.randint(55, 70),
        "b_mrr": random.randint(45, 60),
        "b_lat": random.randint(10, 50),
        "r_hit": random.randint(83, 90),
        "r_mrr": random.randint(75, 85),
        "r_lat": random.randint(120, 350),
        "rr_hit": random.randint(88, 95),
        "rr_mrr": random.randint(82, 90),
        "rr_lat": random.randint(200, 500),
        "summary": random.choice(SUMMARIES),
    }
    TECH_BLOG.append((name, content))


# ============================================================
# 域 D: 企业制度文档 (20篇)
# ============================================================
ENTERPRISE = []
policies = [
    ("信息安全管理制度", "信息安全管理委员会", "数据安全法"),
    ("数据分级分类管理办法", "数据治理委员会", "个人信息保护法"),
    ("AI 模型使用规范", "AI 伦理委员会", "生成式人工智能服务管理办法"),
    ("员工信息安全手册", "人力资源部", "网络安全法"),
    ("研发项目管理办法", "研发中心", ""),
    ("供应商信息安全评估标准", "采购部", "数据安全法"),
    ("事件应急响应规程", "安全运营中心", "网络安全法"),
    ("远程办公安全指南", "IT 服务台", ""),
    ("代码与知识产权管理办法", "法务部", ""),
    ("数据跨域传输安全管理规定", "数据治理委员会", "数据安全法"),
    ("外部合作 AI 应用评估流程", "AI 伦理委员会", ""),
    ("系统上线安全审查清单", "安全运营中心", ""),
    ("个人信息保护实施细则", "法务部", "个人信息保护法"),
    ("第三方 API 接入安全规范", "技术架构组", ""),
    ("日志与审计管理办法", "安全运营中心", ""),
    ("内部数据共享审批流程", "数据治理委员会", "数据安全法"),
    ("AI 生成内容标识规范", "AI 伦理委员会", "生成式人工智能服务管理办法"),
    ("员工离职信息安全交接流程", "人力资源部", ""),
    ("安全培训与考核管理办法", "人力资源部", ""),
    ("云计算资源使用管理规定", "IT 服务台", ""),
]
securities = ["内部公开", "内部秘密", "商业秘密", "核心机密"]
levels_desc = [
    ("L1 公开", "可对外公开的信息", "公司介绍、招聘信息", "无限制"),
    ("L2 内部", "仅限内部使用", "组织架构、内部通知", "不可外传"),
    ("L3 敏感", "重要业务数据", "客户信息、财务数据", "加密传输"),
    ("L4 机密", "核心商业机密", "技术专利、战略规划", "最小知悉、物理隔离"),
]
event_levels = [
    ("P0", "核心业务中断/数据泄露", 15, "CEO + CTO"),
    ("P1", "重要功能受损/潜在泄露", 30, "部门负责人"),
    ("P2", "非关键功能问题", 120, "相关团队"),
    ("P3", "咨询或建议", 720, "工单处理"),
]

for i, (title, org, law) in enumerate(policies, 1):
    name = f"enterprise_policy/policy_{i:02d}_{title[:8]}.md"
    doc_id = f"POLICY-2026{i:03d}"
    ver_major = random.randint(1, 3)
    ver_minor = random.randint(0, 6)
    mins_lk = random.randint(3, 7)
    pw_len = random.randint(8, 16)
    pw_expire = random.randint(30, 90)
    back_int = random.randint(1, 24)
    ret_days = random.randint(30, 365)
    resp_mins = 15 if i % 4 == 0 else 30

    basis = "，依据国家《" + law + "》"
    law_text = basis if law else ""

    content = f"""# {title}

## 文档控制

| 字段 | 内容 |
|------|------|
| **文档编号** | {doc_id} |
| **版本** | v{ver_major}.{ver_minor} |
| **密级** | {random.choice(securities)} |
| **发布部门** | {org} |
| **生效日期** | 2026-{random.randint(1, 6):02d}-01 |
| **适用范围** | 全体员工及合作方 |

---

## 第一章 总则

### 第一条 目的

为规范公司 {random.choice(["信息安全", "数据管理", "AI 技术应用", "项目管理", "合规运营"])}工作，保障业务连续性和数据安全，特制定本制度。

### 第二条 适用范围

本制度适用于 {random.choice(["公司全体员工", "技术研发部门", "数据相关岗位人员"])}，以及所有接入公司信息系统的第三方合作方。

### 第三条 基本原则

1. **最小权限原则**: 员工只应拥有完成本职工作所必需的最小权限
2. **责任到人原则**: 每项操作应有明确的责任人
3. **安全与发展平衡原则**: 安全管控不能过度影响业务效率
4. **持续改进原则**: 制度和流程应定期评审和优化

### 第四条 制度依据

本制度{law_text}制定。

## 第二章 管理要求

### 2.1 组织职责

**{org}** 是本制度的管理责任部门，主要职责包括:
1. 制定和修订相关管理制度
2. 组织安全培训和意识教育
3. 定期开展合规检查和风险评估
4. 建立考核机制，将合规纳入绩效评估

### 2.2 人员管理

#### 2.2.1 入职安全

所有新员工在入职 **{mins_lk}** 个工作日内必须完成:
- 签署 **信息安全承诺书**
- 参加 **{random.randint(2, 8)}** 学时的安全培训
- 通过安全合规考核(及格线 **{random.randint(60, 80)}** 分)
- 设置符合密码策略的账户密码

#### 2.2.2 日常规范

```yaml
password_policy:
  min_length: {pw_len}
  require_uppercase: true
  expire_days: {pw_expire}

device_policy:
  screen_lock: "{random.randint(1, 5)}分钟无操作自动锁定"
  personal_software: "未经审批不得安装"

data_handling:
  - 不得将公司数据存储到未经批准的云服务
  - 打印的涉密文档须在 {random.randint(1, 7)} 日内归档或销毁
```

#### 2.2.3 离职安全

员工离职时必须完成:
1. **{random.randint(1, 3)}** 个工作日内提交安全交接清单
2. 交还所有公司资产(设备、门禁卡、证书等)
3. 回收所有系统权限

### 2.3 数据分级管理

公司数据按敏感程度分为四个等级:

| 等级 | 定义 | 示例 | 管控要求 |
|------|------|------|---------|
| {levels_desc[0][0]} | {levels_desc[0][1]} | {levels_desc[0][2]} | {levels_desc[0][3]} |
| {levels_desc[1][0]} | {levels_desc[1][1]} | {levels_desc[1][2]} | {levels_desc[1][3]} |
| {levels_desc[2][0]} | {levels_desc[2][1]} | {levels_desc[2][2]} | {levels_desc[2][3]} |
| {levels_desc[3][0]} | {levels_desc[3][1]} | {levels_desc[3][2]} | {levels_desc[3][3]} |

### 2.4 数据生命周期

- **存储**: L3 及以上数据必须使用 AES-256-GCM 加密存储
- **备份**: 核心数据每 **{back_int} 小时** 全量备份，留存 **{ret_days} 天**
- **传输**: 涉密数据必须使用 TLS 1.3 加密通道
- **销毁**: 达到保留期限后 **{random.randint(30, 180)}** 天内完成安全删除

### 2.5 AI 应用管理

员工使用 AI 工具时须遵守:
1. 禁止将公司内部数据输入未经批准的 AI 服务
2. 使用 AI 代码助手时务必审查生成代码的安全性
3. AI 生成内容须标注"AI 生成"或"AI 辅助"标识
4. 涉及客户数据处理的 AI 应用需通过相关伦理委员会审批

### 2.6 事件管理

事件分级:

| 等级 | 定义 | 响应时限 | 报告路径 |
|------|------|---------|---------|
| {event_levels[0][0]} | {event_levels[0][1]} | **{event_levels[0][2]} 分钟** | {event_levels[0][3]} |
| {event_levels[1][0]} | {event_levels[1][1]} | **{event_levels[1][2]} 分钟** | {event_levels[1][3]} |
| {event_levels[2][0]} | {event_levels[2][1]} | **{event_levels[2][2]} 分钟** | {event_levels[2][3]} |
| {event_levels[3][0]} | {event_levels[3][1]} | **{event_levels[3][2]} 分钟** | {event_levels[3][3]} |

## 第三章 考核与处罚

各业务部门需每 **{random.randint(1, 6)}** 个月开展一次合规自查，每 **{random.randint(6, 12)}** 个月组织一次全面审计。

违规处罚:
| 违规级别 | 情形 | 处罚措施 |
|---------|------|---------|
| 严重违规 | 故意泄露机密数据 | 解除劳动合同 + 法律追究 |
| 一般违规 | 违反数据分级管理 | 书面警告 + 绩效降级 |
| 轻微违规 | 未锁定屏幕 | 通报批评 + 再培训 |

## 第四章 附则

本制度由 **{org}** 负责解释和修订，自发布之日起生效。

---
*本制度为受控文档，未经授权不得复制或转发。*
"""
    ENTERPRISE.append((name, content))


# ============================================================
# 执行生成
# ============================================================
def generate_all():
    if KB_DIR.exists():
        shutil.rmtree(KB_DIR)

    for section, label in [
        (AI_INDUSTRY, "ai_industry"),
        (TECH_PRODUCT, "tech_product"),
        (TECH_BLOG, "tech_blog"),
        (ENTERPRISE, "enterprise_policy"),
    ]:
        for name, content in section:
            _write_file(KB_DIR / name, content)
        print(f"  {label}/: {len(section)} 篇")

    print(f"\n文档生成完成! 共 {FILES_CREATED} 个文件")
    print(f"目录: {KB_DIR}")


if __name__ == "__main__":
    generate_all()
