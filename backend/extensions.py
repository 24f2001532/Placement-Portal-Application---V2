import os

from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from redis import Redis
from redis.exceptions import ConnectionError

db = SQLAlchemy()
jwt = JWTManager()

_redis_url = os.environ.get('REDIS_URL', 'redis://127.0.0.1:6379/1')
redis_client = Redis.from_url(_redis_url)

def safe_redis_get(key):
    try:
        return redis_client.get(key)
    except ConnectionError:
        print("[CACHE WARNING] Redis is offline. Bypassing cache loop.")
        return None

def safe_redis_setex(key, time, payload):
    try:
        redis_client.setex(key, time, payload)
    except ConnectionError:
        pass
