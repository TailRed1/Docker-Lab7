# 1. Завантаження стартового проєкту

git clone --depth 1 https://github.com/lisnayk/znu-lab-starters.git "$env:TEMP\znu-lab7-starters"

Copy-Item -Path "$env:TEMP\znu-lab7-starters\conteinerization\labs\07-swarm\starter\*" -Destination . -Recurse -Force

# 2. Налаштування AWS

Створено Security Group swarm-sg.

Вхідні правила:

22 TCP - 0.0.0.0/0
80 TCP - 0.0.0.0/0
2377 TCP - swarm-sg
7946 TCP - swarm-sg
7946 UDP - swarm-sg
4789 UDP - swarm-sg

Створено три інстанси EC2:

lab7-manager-1
lab7-worker-1
lab7-worker-2

Ubuntu 26.04 LTS
Instance type: t3.micro
Availability Zone: us-east-1c
Storage: 8 GiB

Docker встановлено автоматично через user-data.sh.

# 3. Підключення через SSH

$key = "$env:USERPROFILE\Downloads\labsuser.pem"

ssh -i "$key" ubuntu@54.243.19.58
ssh -i "$key" ubuntu@3.81.115.210
ssh -i "$key" ubuntu@98.94.98.23

# 4. Перевірка Docker на кожному вузлі

cloud-init status --wait
ls -l /var/tmp/docker-ready
id -nG
docker --version
docker ps

Результат:

status: done
Docker version 29.10.1
Docker працює без sudo.

# 5. Ініціалізація Docker Swarm

PRIVATE_IP=$(hostname -I | awk '{print $1}')
echo "$PRIVATE_IP"

Результат:

172.31.32.196

docker swarm init --advertise-addr "$PRIVATE_IP"

# 6. Підключення робочих вузлів

docker swarm join --token <WORKER_TOKEN> 172.31.32.196:2377

Команду виконано на обох Worker.
Справжній токен не зберігається в репозиторії.

# 7. Перевірка кластера

docker node ls

Результат:

ip-172-31-32-196 Ready Active Leader
ip-172-31-44-145 Ready Active
ip-172-31-47-181 Ready Active

# 8. Передавання файлів на Manager

ssh -i "$key" ubuntu@54.243.19.58 "mkdir -p ~/lab7"

scp -i "$key" compose.yaml nginx.conf app.py ubuntu@54.243.19.58:~/lab7/

На Manager:

cd ~/lab7
ls -la

# 9. Розгортання стеку

docker stack deploy -c compose.yaml lab7

docker stack services lab7

docker service ps --no-trunc lab7_proxy
docker service ps --no-trunc lab7_web
docker service ps --no-trunc lab7_redis

Результат:

lab7_proxy 1/1
lab7_redis 1/1
lab7_web 2/2

Redis працює на Manager.
Репліки web працюють на Worker 1 та Worker 2.

# 10. Перевірка застосунку

http://54.243.19.58/
http://3.81.115.210/
http://98.94.98.23/

curl.exe -I http://54.243.19.58/

1..6 | ForEach-Object { curl.exe -s http://54.243.19.58/api }

Застосунок відображає версію 1.0,
персональні дані, назву вузла,
ID контейнера та спільний лічильник Redis.

# 11. Дренаж робочого вузла

docker node update --availability drain ip-172-31-44-145

docker node ls
docker service ps lab7_web
docker stack services lab7

Worker 1 отримав статус Drain.
Репліку web перенесено на Manager.
Стара задача перейшла у стан Shutdown.

# 12. Повернення вузла до роботи

docker node update --availability active ip-172-31-44-145

docker node ls

Усі три вузли знову Active.

# 13. Масштабування

docker service scale lab7_web=4

docker service ps lab7_web
docker stack services lab7

Результат:

lab7_web 4/4
lab7_proxy 1/1
lab7_redis 1/1

Чотири репліки розподілено між трьома вузлами.

# 14. Поступове оновлення

docker service update --env-add APP_VERSION=2.0 lab7_web

docker service ps lab7_web
docker stack services lab7

Застосунок оновлено до версії 2.0.
Лічильник Redis не скинувся.

# 15. Відкат до попередньої версії

docker service rollback lab7_web

docker service ps lab7_web
docker stack services lab7

Відновлено версію 1.0.

Перевірено шість послідовних запитів.
Усі запити повернули version=1.0.
Лічильник Redis збільшився з 22 до 27.
Запити розподіляються між різними контейнерами.

# 16. Завершення роботи

На Manager:

docker stack rm lab7
docker stack ls
docker service ls

На Worker 1 та Worker 2:

docker swarm leave

На Manager:

docker swarm leave --force

Три інстанси EC2 зупинено через AWS Console.