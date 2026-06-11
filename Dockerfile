# Use standard Python on Linux
FROM python:3.10-slim

WORKDIR /app

# Install System Dependencies (Java for Kafka, g++ for C++, Redis, wget)
RUN apt-get update && apt-get install -y \
    default-jre \
    g++ \
    redis-server \
    wget \
    && rm -rf /var/lib/apt/lists/*

# Download and Extract Official Apache Kafka
RUN wget [https://downloads.apache.org/kafka/3.6.1/kafka_2.13-3.6.1.tgz](https://downloads.apache.org/kafka/3.6.1/kafka_2.13-3.6.1.tgz) -O /tmp/kafka.tgz \
    && mkdir /opt/kafka \
    && tar -xzf /tmp/kafka.tgz -C /opt/kafka --strip-components=1 \
    && rm /tmp/kafka.tgz

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN chmod +x start.sh

# Hugging Face Spaces requires port 7860
EXPOSE 7860

CMD ["./start.sh"]