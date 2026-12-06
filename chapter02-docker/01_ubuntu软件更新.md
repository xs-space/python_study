###
# 1. 刷新软件包索引（你刚才已经做过了，再跑一次也无妨）
sudo apt update

# 2. 执行普通升级（不会删除现有包）
sudo apt upgrade -y

# 3. 完整升级（处理依赖变化，可能移除旧包，比如旧内核）
sudo apt full-upgrade -y

# 4. 清理不再需要的旧包
sudo apt autoremove --purge -y




# 1. 更新索引并安装依赖
sudo apt update
sudo apt install ca-certificates curl
 
# 2. 创建 keyring 目录
sudo install -m 0755 -d /etc/apt/keyrings
 
# 3. 下载官方 GPG 公钥
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
 
# 4. 写入软件源配置
sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
 
# 5. 再次更新索引
sudo apt update


sudo apt install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin



sudo groupadd docker
sudo usermod -aG docker $USER
newgrp docker




sudo mkdir -p /etc/docker
sudo tee /etc/docker/daemon.json <<-'EOF'
{
  "registry-mirrors": [
    "https://docker.1ms.run",
    "https://hub.rat.dev",
    "https://docker.hpcloud.cloud",
    "https://docker.m.daocloud.io",
    "https://docker.tbedu.top/"
  ]
}
EOF
sudo systemctl daemon-reload
sudo systemctl restart docker


docker info | grep -A 5 "Registry Mirrors"



sudo mkdir -p /etc/docker
sudo tee /etc/docker/daemon.json <<-'EOF'
{
  "registry-mirrors": ["https://2irtznhc.mirror.aliyuncs.com"]
}
EOF
sudo systemctl daemon-reload
sudo systemctl restart docker

# 使用毫秒镜像拉取（注意路径里要加 library）
docker pull docker.1ms.run/library/neo4j:5.26.0

# 或者使用 DaoCloud
docker pull docker.m.daocloud.io/library/neo4j:5.26.0


{
  "registry-mirrors": [

  ]
}