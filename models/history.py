from datetime import datetime

from sqlalchemy import Integer, DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class History(Base):
    """
    浏览历史表ORM模型
    """
    __tablename__ = 'history'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment='历史ID')
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, comment='用户ID')
    news_id: Mapped[int] = mapped_column(Integer, nullable=False, comment='新闻ID')
    view_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, comment='浏览时间')

    def __repr__(self):
        return f"<History(id={self.id}, user_id={self.user_id}, news_id={self.news_id})>"
