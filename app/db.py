import os
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    URL, CheckConstraint, DateTime, ForeignKey, create_engine, func
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'review', 'checking', 'cooking', "
            "'ready', 'delivery', 'delivered', 'rejected', 'expired')"
        ),
        CheckConstraint("quantity BETWEEN 1 AND 20"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    number: Mapped[str] = mapped_column(unique=True)
    status: Mapped[str] = mapped_column(index=True, default="draft")
    customer: Mapped[str]
    restaurant: Mapped[str]
    dish: Mapped[str]
    quantity: Mapped[int]
    street: Mapped[str]
    house: Mapped[str | None]
    food_ok: Mapped[bool | None]
    zone_ok: Mapped[bool | None]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
        onupdate=func.now()
    )


class History(Base):
    __tablename__ = "history"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("orders.id"), index=True
    )
    action: Mapped[str]
    from_status: Mapped[str | None]
    to_status: Mapped[str]
    actor_role: Mapped[str]
    actor: Mapped[str]
    comment: Mapped[str | None]
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


url = URL.create(
    "postgresql+psycopg2", username="postgres",
    password=os.environ["POSTGRES_PASSWORD"],
    host=os.getenv("DB_HOST", "localhost"), database="postgres",
)
engine = create_engine(url, connect_args={"connect_timeout": 3})
Session = sessionmaker(engine, expire_on_commit=False)


def get_db():
    with Session() as db:
        yield db
