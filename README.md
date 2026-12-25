# Доставка еды

РГЗ по дисциплине «Разработка программных приложений». Вариант 14.

[![CI](https://github.com/Viktorifilx/rgz_7s/actions/workflows/pipeline.yml/badge.svg)](https://github.com/Viktorifilx/rgz_7s/actions/workflows/pipeline.yml)

## Запуск в PowerShell

В каталоге проекта при запущенном Docker Desktop выполните команды ниже.
При первом запуске задайте новый пароль учебной БД. Для последующих запусков с тем же томом указывайте тот же пароль.

```powershell
$env:POSTGRES_PASSWORD = Read-Host "Пароль PostgreSQL" -MaskInput
docker compose up -d --build
docker compose ps -a
```

Команда с `-MaskInput` рассчитана на PowerShell 7. В Windows PowerShell 5.1 вместо первой строки используйте `$env:POSTGRES_PASSWORD = (Get-Credential -UserName postgres -Message "Пароль PostgreSQL").GetNetworkCredential().Password`.

Откройте [Swagger UI](http://localhost:8000/docs) и [проверку БД](http://localhost:8000/health). Сервис migrate завершается с кодом 0 после создания таблиц. Приложение и БД продолжают работать.

## Пример заказа

В Swagger UI выберите POST /api/v1/orders, нажмите Try it out. Укажите X-Role равным client и X-Actor равным Anna. В заголовках используйте латиницу.

```json
{
  "customer": "Анна",
  "restaurant": "Вилка",
  "dish": "Паста",
  "quantity": 2,
  "street": "Ленина",
  "house": "12"
}
```

Скопируйте id из ответа. Выполняйте POST /api/v1/orders/{id}/actions/{action} с этим id, ролью из таблицы и именем исполнителя в X-Actor.

| action | X-Role | Тело запроса |
|---|---|---|
| submit | client | {} |
| approve | support | {} |
| check_food | restaurant | {"food_ok":true} |
| check_zone | courier | {"zone_ok":true} |
| confirm | system | {} |
| finish | restaurant | {} |
| pick_up | courier | {} |
| deliver | courier | {} |

Для просмотра истории выполните GET /api/v1/orders/{id}/history. Остальные варианты описаны в [таблице переходов](docs/transitions.md).

## Тесты и остановка

```powershell
docker compose run --rm --no-deps -v "${PWD}/tests:/project/tests:ro" app python -m pytest -p no:cacheprovider -v tests
docker compose run --rm --no-deps -v "${PWD}/tests:/project/tests:ro" app ruff check --no-cache app scripts tests
docker compose down
```

Тесты создают учебные заказы. Для остановки с сохранением данных используйте команду down без удаления томов.

## GitHub Actions

Добавьте секрет POSTGRES_PASSWORD в Settings → Secrets and variables → Actions. Не включайте пароль в файлы проекта. Пригласите второго участника в качестве collaborator. Оба участника работают в ветках одного репозитория.

Для main задайте обязательное слияние через pull request и проверки lint, test, build. Запретите удаление ветки и force push, оставьте список исключений пустым. Для deploy нужен успешный push в main после слияния.
