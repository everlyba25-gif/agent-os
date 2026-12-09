import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Float, Boolean
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector
from .session import Base

class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(50), default="company")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    documents = relationship("Document", back_populates="project", cascade="all, delete-orphan")
    nodes = relationship("Node", back_populates="project", cascade="all, delete-orphan")
    edges = relationship("Edge", back_populates="project", cascade="all, delete-orphan")
    wiki_pages = relationship("WikiPage", back_populates="project", cascade="all, delete-orphan")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(255), nullable=False)
    file_path = Column(String(1024), nullable=False)
    file_type = Column(String(50), nullable=False)
    content = Column(Text, nullable=True)
    status = Column(String(50), default="pending")
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    project = relationship("Project", back_populates="documents")
    topic = relationship("Topic", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")
    structures = relationship("DocumentStructure", back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    page_number = Column(Integer, nullable=True)
    embedding = Column(Vector(1536), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    document = relationship("Document", back_populates="chunks")
    nodes = relationship("Node", back_populates="source_chunk")
    edges = relationship("Edge", back_populates="source_chunk")


class Node(Base):
    __tablename__ = "nodes"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    type = Column(String(50), nullable=False)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    properties = Column(JSON, default=dict)
    source_chunk_id = Column(Integer, ForeignKey("document_chunks.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    project = relationship("Project", back_populates="nodes")
    source_chunk = relationship("DocumentChunk", back_populates="nodes")

    edges_out = relationship("Edge", foreign_keys="Edge.source_node_id", back_populates="source_node", cascade="all, delete-orphan")
    edges_in = relationship("Edge", foreign_keys="Edge.target_node_id", back_populates="target_node", cascade="all, delete-orphan")


class Edge(Base):
    __tablename__ = "edges"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    source_node_id = Column(Integer, ForeignKey("nodes.id", ondelete="CASCADE"), nullable=False)
    target_node_id = Column(Integer, ForeignKey("nodes.id", ondelete="CASCADE"), nullable=False)
    type = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    properties = Column(JSON, default=dict)
    source_chunk_id = Column(Integer, ForeignKey("document_chunks.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    project = relationship("Project", back_populates="edges")
    source_chunk = relationship("DocumentChunk", back_populates="edges")

    source_node = relationship("Node", foreign_keys=[source_node_id], back_populates="edges_out")
    target_node = relationship("Node", foreign_keys=[target_node_id], back_populates="edges_in")


class WikiPage(Base):
    __tablename__ = "wiki_pages"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False, index=True)
    filepath = Column(String(1024), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    project = relationship("Project", back_populates="wiki_pages")


class DocumentStructure(Base):
    __tablename__ = "document_structures"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    parent_id = Column(Integer, ForeignKey("document_structures.id", ondelete="CASCADE"), nullable=True)
    title = Column(String(255), nullable=False)
    level = Column(Integer, default=1)
    page_number = Column(Integer, nullable=True)
    content_preview = Column(Text, nullable=True)

    document = relationship("Document", back_populates="structures")
    parent = relationship("DocumentStructure", remote_side=[id], backref="children", cascade="all")


class EntitySynonym(Base):
    __tablename__ = "entity_synonyms"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    node_type = Column(String(50), nullable=False)
    name_a = Column(String(255), nullable=False)
    name_b = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class QueryLog(Base):
    __tablename__ = "query_logs"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    session_id = Column(String(64), nullable=True)
    query = Column(Text, nullable=False)
    answer = Column(Text, nullable=True)
    source_chunk_ids = Column(JSON, nullable=True)
    wiki_pages_used = Column(JSON, nullable=True)
    latency_ms = Column(Float, nullable=True)
    feedback_score = Column(Integer, nullable=True)
    feedback_comment = Column(Text, nullable=True)
    deep_search = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id = Column(String(100), nullable=False, index=True)
    name = Column(String(255), nullable=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class IngestionTask(Base):
    __tablename__ = "ingestion_tasks"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(20), default="pending")
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)


class Topic(Base):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, index=True)
    uid = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    type = Column(String(16), nullable=False, default="topic")
    parent_id = Column(Integer, ForeignKey("topics.id", ondelete="CASCADE"), nullable=True)
    color = Column(String(16), default="#3b82f6")
    path = Column(Text, nullable=False)
    expanded = Column(Boolean, default=True)
    sort_order = Column(Integer, default=0)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    project = relationship("Project")
    parent = relationship("Topic", remote_side=[id], backref="children", cascade="all")
    documents = relationship("Document", back_populates="topic")


class DocumentProfile(Base):
    __tablename__ = "document_profiles"

    id = Column(String(50), primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    icon = Column(String(20), default="🤖")
    color = Column(String(20), default="#3b82f6")
    description = Column(Text, nullable=True)
    soul_prompt = Column(Text, nullable=False)
    allowed_tools = Column(JSON, default=list)
    retrieval_mode = Column(String(50), default="hybrid")
    output_format = Column(String(50), default="standard")
    model = Column(String(100), nullable=True)
    temperature = Column(Float, default=0.2)
    is_builtin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    sessions = relationship("TutorSession", back_populates="profile")


class TutorSession(Base):
    __tablename__ = "tutor_sessions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    mode = Column(String(50), nullable=False)
    profile_id = Column(String(50), ForeignKey("document_profiles.id", ondelete="SET NULL"), nullable=True, default="default")
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    profile = relationship("DocumentProfile", back_populates="sessions")
    messages = relationship("TutorMessage", back_populates="session", cascade="all, delete-orphan")


class TutorMessage(Base):
    __tablename__ = "tutor_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("tutor_sessions.id", ondelete="CASCADE"), nullable=False)
    profile_id = Column(String(50), nullable=True)
    role = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    thinking = Column(Text, nullable=True)
    source = Column(String(50), default="cloud")
    sources = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    session = relationship("TutorSession", back_populates="messages")


class SmartNote(Base):
    __tablename__ = "smart_notes"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True)
    topic_id = Column(Integer, ForeignKey("topics.id", ondelete="CASCADE"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    cues = Column(JSON, default=list)             # List of keywords, cues, guiding questions
    content = Column(Text, nullable=False)        # Detailed note body in Markdown
    summary = Column(Text, nullable=True)         # Executive bottom summary
    tags = Column(JSON, default=list)             # Category tags
    source_citations = Column(JSON, default=list) # [{doc_name, page, excerpt, chunk_id}]
    flashcards = Column(JSON, default=list)       # [{front, back, hint}]
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    project = relationship("Project")
    topic = relationship("Topic")


class SpacePageChunk(Base):
    __tablename__ = "space_page_chunks"

    id = Column(String(64), primary_key=True, index=True)
    page_id = Column(String(64), nullable=False, index=True)
    space_id = Column(String(64), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    title = Column(String(255), default="")
    content = Column(Text, nullable=False)
    header_path = Column(String(500), default="")
    embedding = Column(Vector(1536), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

