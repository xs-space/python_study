### docker

docker --version
docker compose version

docker images
docker ps
docker pull mysql:8.0.45
docker mongo:7.0
sudo mkdir -p /home/xs/export/datas/mongo/data
docker pull docker.1ms.run/library/postgres:16
docker pull elasticsearch:8.11.3
docker pull docker.m.daocloud.io/library/postgres:16
docker pull docker.xuanyuan.me/library/postgres:16

docker tag docker.1ms.run/library/postgres:16 postgres:16
# 创建数据目录
sudo mkdir -p /home/xs/export/datas/pgsql/data
# 将目录所有者改为 UID 999
sudo chown -R 999:999 /home/xs/export/datas/pgsql/data

docker run -d --name mysql-serve \
  -p 3306:3306 \
  -v /home/xs/export/datas/mysql/data:/var/lib/mysql \
  -e MYSQL_ROOT_PASSWORD=12345678 \
  mysql:8.0.45

docker run -d --name neo4j-serve \
  -p 7474:7474 -p 7687:7687 \
  -v /home/xs/export/datas/neo4j/data:/data \
  -e NEO4J_AUTH=neo4j/12345678 \
  -e NEO4J_server_http_listen__address=0.0.0.0:7474 \
  neo4j:5.26.0

docker run -d --name redis-serve \
  -p 6379:6379 \
  -v /home/xs/export/datas/redis/data:/data \
  redis:7.2 \
  redis-server --appendonly yes --requirepass "123456"

docker run -d --name pgsql-serve \
  -p 5432:5432 \
  -v /home/xs/export/datas/pgsql/data:/var/lib/postgresql/data \
  -e POSTGRES_PASSWORD=123456 \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_DB=postgres \
  postgres:16

# 启动容器（带 root 账号密码）
docker run -d --name mongo-serve \
  -p 27017:27017 \
  -v /home/xs/export/datas/mongo/data:/data/db \
  -e MONGO_INITDB_ROOT_USERNAME=admin \
  -e MONGO_INITDB_ROOT_PASSWORD=12345678 \
  mongo:7.0


elasticsearch
# 1. 临时调整虚拟内存映射数（立即生效）
sudo sysctl -w vm.max_map_count=262144

# 2. 启动 ES 容器（单节点模式，关闭安全认证，限制内存）
docker run -d --name es-serve \
  -p 9200:9200 -p 9300:9300 \
  -e "discovery.type=single-node" \
  -e "xpack.security.enabled=false" \
  -e "ES_JAVA_OPTS=-Xms1g -Xmx1g" \
  elasticsearch:8.15.0

docker stop mysql-serve
docker ps -a
docker rm 


docker compose up -d
docker compose ps
docker compose logs python-app
docker compose down
docker compose down -v


docker save mysql:8.0.45 -o ./mysql-8.0.45.tar
docker save pre-python-app:latest -o ./python-app.tar


docker load -i ./mysql-8.0.45.tar
docker load -i ./python-app.tar



cd /etc/netplan;
ls;

sudo vim 00-installer-config.yaml;

network:
  ethernets:
    ens33:
      dhcp4: false
      addresses: [192.168.100.101/24]
      routes:
        - to: default
          via: 192.168.100.2
      nameservers:
        addresses: [192.168.100.2]
  version: 2

  sudo netplan apply;



docker pull neo4j:5.26.0

