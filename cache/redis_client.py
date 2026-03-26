import redis

redis_client = redis.Redis(
    host="localhost",
    port=6379,
    decode_responses=True  # returns strings instead of bytes
)

redis_client.set("test_key", "hello")
value = redis_client.get("test_key")

print(value)