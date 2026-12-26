from datetime import datetime, timezone
from sqlalchemy import create_engine, event, Integer, inspect
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from config import DATABASE_URL

class Base(DeclarativeBase):
    pass

class Entity(Base):
    __abstract__ = True
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    def as_dict(self):
        return {c.key: getattr(self,c.key) for c in inspect(self).mapper.column_attrs if c.key != 'password_hash'}

def now():
    return datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec='seconds')

engine = create_engine(DATABASE_URL, connect_args={'check_same_thread': False, 'timeout': 15} if DATABASE_URL.startswith('sqlite') else {})
if DATABASE_URL.startswith('sqlite'):
    @event.listens_for(engine, 'connect')
    def sqlite_fk(conn, _):
        conn.execute('PRAGMA foreign_keys=ON')
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
