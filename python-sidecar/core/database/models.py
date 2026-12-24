import struct
from datetime import datetime
from typing import Optional

from pydantic import TypeAdapter
from sqlalchemy import Integer, String, DateTime, ForeignKey, func, Boolean, \
  LargeBinary, Float, text, Index, select
from sqlalchemy.orm import declarative_base, relationship, Mapped, mapped_column, Session

from common.constants import FMT
from schemas import ScanConfig

Base = declarative_base()

class ReviewQueueModel(Base):
  __tablename__ = "review_queue"
  __table_args__ = (
    Index(
      "ix_review_queue_found_pending",
      "suggested_person_id",
      "best_similarity",
      sqlite_where=text(
        "is_reviewed = 0 AND is_ignored = 0 AND suggested_person_id IS NOT NULL"
      ),
    ),
    Index(
      "ix_review_queue_unknown_pending",
      "id",
      sqlite_where=text(
        "is_reviewed = 0 AND is_ignored = 0 AND suggested_person_id IS NULL"
      ),
    ),
  )

  id: Mapped[int] = mapped_column(
    Integer,
    primary_key=True,
  )

  job_id: Mapped[str] = mapped_column(
    String(36),
    nullable=True
  )

  suggested_person_id: Mapped[Optional[int]] = mapped_column(
    ForeignKey("known_faces.id", ondelete="SET NULL"),
    nullable=True,
  )

  rejected_person_id: Mapped[Optional[int]] = mapped_column(
    ForeignKey("known_faces.id", ondelete="SET NULL"),
    nullable=True,
  )

  source_path: Mapped[str] = mapped_column(
    String(1024),
    nullable=False,
  )

  frame_hash: Mapped[str] = mapped_column(
    String(128),
    nullable=False,
  )

  box_hash: Mapped[str] = mapped_column(
    String(128),
    nullable=False,
  )

  thumbnail_blob: Mapped[Optional[bytes]] = mapped_column(
    LargeBinary,
    nullable=True,
  )

  embedding_blob: Mapped[bytes] = mapped_column(
    LargeBinary,
    nullable=False,
  )

  box: Mapped[bytes] = mapped_column(
    LargeBinary,
    nullable=False,
  )

  best_similarity: Mapped[Optional[float]] = mapped_column(
    Float,
    nullable=True,
  )

  is_reviewed: Mapped[bool] = mapped_column(
    Boolean,
    server_default=text("0"),
    nullable=False,
  )

  is_ignored: Mapped[bool] = mapped_column(
    Boolean,
    server_default=text("0"),
    nullable=False,
  )

  created_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    server_default=func.now(),
    nullable=False,
  )

  reviewed_at: Mapped[Optional[datetime]] = mapped_column(
    DateTime(timezone=True),
    nullable=True,
  )

  person: Mapped[Optional["KnownFacesModel"]] = relationship(
    back_populates="suggested_reviews",
    foreign_keys=[suggested_person_id],
  )

  rejected_person: Mapped[Optional["KnownFacesModel"]] = relationship(
    back_populates="rejected_reviews",
    foreign_keys=[rejected_person_id],
  )

  def set_bbox(self, x1: float, y1: float, x2: float, y2: float):
    self.box = struct.pack(FMT, x1, y1, x2, y2)

  def get_bbox(self) -> tuple[float, float, float, float]:
    return struct.unpack(FMT, self.box)

class FaceReferenceModel(Base):
  __tablename__ = "face_references"

  id: Mapped[int] = mapped_column(Integer, primary_key=True)
  person_id: Mapped[int] = mapped_column(Integer,
    ForeignKey("known_faces.id", ondelete="CASCADE"),
    nullable=False,
  )
  embedding_blob: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
  thumbnail_blob: Mapped[Optional[bytes]] = mapped_column(LargeBinary, nullable=True)
  pose_tag: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
  created_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    server_default=func.now(),
    nullable=False,
  )

  person: Mapped["KnownFacesModel"] = relationship(back_populates="references")


class KnownFacesModel(Base):
  __tablename__ = "known_faces"

  id: Mapped[int] = mapped_column(Integer, primary_key=True)
  name: Mapped[str] = mapped_column(String(255), nullable=False)
  created_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    server_default=func.now(),
    nullable=False,
  )

  references: Mapped[list["FaceReferenceModel"]] = relationship(
    back_populates="person",
    cascade="all, delete-orphan",
  )

  suggested_reviews: Mapped[list["ReviewQueueModel"]] = relationship(
    back_populates="person",
    foreign_keys="ReviewQueueModel.suggested_person_id",
  )

  rejected_reviews: Mapped[list["ReviewQueueModel"]] = relationship(
    back_populates="rejected_person",
    foreign_keys="ReviewQueueModel.rejected_person_id",
  )

class SettingsModel(Base):
  __tablename__ = "settings"
  key: Mapped[str] = mapped_column(String(255), nullable=False, primary_key=True)
  value: Mapped[str] = mapped_column(String(255), nullable=False)
  updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

  @classmethod
  def get_settings(cls, session: Session) -> ScanConfig:
    # Get all available settings record.
    results = session.execute(select(cls)).scalars().all()
    # Initialise pydantic model for settings
    sc = ScanConfig()
    # Iterate over available settings
    for result in results:
      # Isolate setting key
      key = result.key
      # Add setting to model if expected
      if key in ScanConfig.model_fields.keys():
        # Get expected setting data type
        annotation = ScanConfig.model_fields[key].annotation
        # Convert record str value to expected value
        adapter = TypeAdapter(annotation)
        cast_value = adapter.validate_python(result.value)
        # Set setting value in config model
        setattr(sc, key, cast_value)
    return sc