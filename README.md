# Docker Swarm в AWS — стартер лабораторної 7

Стартер містить вебзастосунок на стандартній бібліотеці Python (`app.py`) для розгортання у трисервісному стеку Docker Swarm (`proxy` на Nginx, `web` на Python і `redis`). Застосунок показує версію, персональні дані студента зі змінних середовища, ім’я вузла, ідентифікатор контейнера та спільний лічильник `hits` із Redis.

Код застосунку готовий, а скрипт ініціалізації EC2 (`user-data.sh`), конфігурацію балансувальника Nginx (`nginx.conf`) та опис стеку (`compose.yaml`) ви створюєте самостійно. Повний хід роботи та вимоги до звіту наведено в Moodle.

## Отримання коду

У Linux, macOS або WSL, у корені свого репозиторію без наявного каталогу `lab7`:

```bash
git clone --depth 1 https://github.com/lisnayk/znu-lab-starters.git /tmp/znu-lab-starters
cp -R /tmp/znu-lab-starters/conteinerization/labs/07-swarm/starter lab7
cd lab7
```

## Склад стартера

| Шлях | Призначення |
|---|---|
| `app.py` | HTTP-сервер на порту `8080` (HTML-сторінка на `/`, текстовий вивід на `/api`, перевірка стану на `/health`). Читає змінні `APP_VERSION`, `STUDENT_NAME`, `STUDENT_GROUP`, `NODE_NAME`, `REDIS_HOST`, `REDIS_PORT`, `PORT`. |
| `.gitignore` | Виключає приватні ключі `*.pem` і `*.key`, файли `.env` та кеш Python із Git. |

## Що потрібно створити

1. `user-data.sh` — скрипт `cloud-init` для автоматичного встановлення Docker Engine і додавання користувача `ubuntu` до групи `docker` на трьох інстансах EC2.
2. `nginx.conf` — конфігурація L7-балансувальника Nginx із директивою `resolver 127.0.0.11 valid=5s`, проксіюванням на `tasks.web:8080` та заголовком `X-Proxy-Node`.
3. `compose.yaml` — опис стеку `lab7` із сервісами `proxy`, `web` (зі своїми `STUDENT_NAME` та `STUDENT_GROUP`) і `redis` у приватній мережі `overlay` `app-net`, із томом `redis_data` та `configs`.
4. `commands.md` — журнал виконаних команд і ключових результатів.

Приватний SSH-ключ `.pem` зберігайте поза репозиторієм.

## Локальна перевірка застосунку

Застосунок не потребує зовнішніх залежностей і запускається на Python 3.12 (або в контейнері `python:3.12-alpine`). Без підключеного Redis лічильник `hits` повертає `unavailable`.

```bash
STUDENT_NAME="Тимков Дмитро Віталійович" STUDENT_GROUP="6.1214-пі-2" python3 app.py
```

У другому терміналі перевірте відповідь сервісу.

```bash
curl -s http://127.0.0.1:8080/health
curl -s http://127.0.0.1:8080/api
```

Після підготовки кластера Docker Swarm в AWS і файлів `nginx.conf` та `compose.yaml` стек розгортається на менеджері командою `docker stack deploy -c compose.yaml lab7`.
