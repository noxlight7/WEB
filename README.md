# Веб-программирование

Учебный проект для дисциплины «Веб-программирование».

Для запуска нужны Docker и Docker Compose. Из корня проекта:

```sh
# При первом запуске создайте .env:
cp .env.example .env
docker compose up --build
```

Откройте [http://localhost:8080](http://localhost:8080).

Документация API доступна в Swagger UI [через Docker](http://localhost:8080/swagger.html) или [через локальный Vite](http://127.0.0.1:5173/swagger.html). Для демонстрации используйте `POST /auth/login/`, создайте книгу через `POST /books/` и подставьте полученный `id` в запросы чтения, изменения и удаления. Swagger UI передаёт CSRF-токен автоматически.

Описание методов находится в [openapi.yaml](frontend/public/openapi.yaml). Файлы [Swagger UI 5.32.2](https://github.com/swagger-api/swagger-ui/releases/tag/v5.32.2) включены в проект для работы без интернета.

Остановка: `docker compose down`.
