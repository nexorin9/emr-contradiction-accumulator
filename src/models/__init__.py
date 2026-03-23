"""
Data models for EMR documents
定义核心数据模型：Document、Event、Statement、Contradiction
"""
from enum import Enum
from typing import Any, Dict, List, Optional
from datetime import datetime
from pydantic import BaseModel, Field


class ContradictionType(str, Enum):
    """矛盾类型枚举"""
    TEMPORAL = "TEMPORAL"         # 时间矛盾
    NUMERICAL = "NUMERICAL"       # 数值矛盾
    LOGICAL = "LOGICAL"           # 逻辑矛盾
    SEMANTIC = "SEMANTIC"         # 语义矛盾


class DocumentType(str, Enum):
    """病历文档类型枚举"""
    EMP = "EMP"                   # 电子病历
    OPER_RECORD = "OPER_RECORD"   # 手术记录
    ANESTHETIC = "ANESTHETIC"     # 麻醉记录
    NURSING = "NURSING"           # 护理记录
    LAB_REPORT = "LAB_REPORT"     # 检验报告
    IMAGE_REPORT = "IMAGE_REPORT" # 影像报告
    OTHER = "OTHER"


class Document(BaseModel):
    """病历文档模型"""
    id: str
    type: DocumentType
    patient_id: str
    timestamp: Optional[datetime] = None
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    source_system: Optional[str] = None  # 来源系统（HIS、EMR等）


class Event(BaseModel):
    """医疗事件模型"""
    id: str
    type: str                    # 事件类型（诊断、医嘱、检查等）
    timestamp: Optional[datetime] = None
    description: str
    related_documents: List[str] = Field(default_factory=list)  # 关联的文档ID
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Statement(BaseModel):
    """陈述句模型"""
    id: str
    text: str
    source_event: Optional[str] = None  # 来源事件ID
    confidence: float = Field(ge=0, le=1, default=1.0)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Contradiction(BaseModel):
    """矛盾对模型"""
    id: str
    type: ContradictionType
    severity: int = Field(ge=1, le=5, default=3)  # 严重程度 1-5
    path: List[str] = Field(default_factory=list)  # 传播路径（事件ID列表）
    impact_score: float = Field(ge=0, le=10, default=0)  # 影响评分 0-10
    explanation: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AnalysisReport(BaseModel):
    """分析报告模型"""
    patient_id: str
    document_count: int
    contradiction_count: int
    risk_score: float = Field(ge=0, le=10, default=0)
    max_severity: int = Field(ge=1, le=5, default=1)
    contradictions: List[Contradiction] = Field(default_factory=list)
    path_graph: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)
