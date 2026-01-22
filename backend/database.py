from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

Base = declarative_base()

class Contact(Base):
    __tablename__ = 'contacts'
    id = Column(Integer, primary_key=True)
    name = Column(String(128), nullable=True)
    phone_number = Column(String(32), nullable=False)
    message = Column(Text, nullable=False)
    status = Column(String(32), nullable=False, default='pending')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# Database setup
engine = create_engine('sqlite:///whatsup_bot.db')
Base.metadata.create_all(engine)

Session = sessionmaker(bind=engine)
session = Session()