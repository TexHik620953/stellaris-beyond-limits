# Stellaris: Beyond Limits

**0.5.1 · Stellaris 4.6.x · Русский / English**

Коллекция из 11 игровых модулей и дополнительного Tick Monitor. Расширяет
ветки оружия, корабельных систем, зданий и исследований, добавляет улучшения
мегасооружений, управление размером планет и галактический координационный узел.

![Модули Beyond Limits](covers.png)

## Steam Workshop

[Коллекция из 11 модулей](https://steamcommunity.com/sharedfiles/filedetails/?id=3862577126) · [Tick Monitor отдельно](https://steamcommunity.com/sharedfiles/filedetails/?id=3862576391)

Подпишитесь на модули и добавьте их в набор Paradox Launcher. Для версии
из Workshop Python не нужен. Не включайте одновременно подписку и локальный
экземпляр. В игре откройте **Указы → Beyond Limits → Принять управление**.

## Локальная установка

Скачайте [архив ветки main](https://github.com/TexHik620953/stellaris-beyond-limits/archive/refs/heads/main.zip)
и распакуйте его в постоянную папку или клонируйте репозиторий. Готовые файлы
модов находятся в `mods/`. Откройте терминал в папке с `scaffold.py`.
Для регистрации нужен Python 3.10 или новее.

**Linux (Steam)**

```bash
python3 scaffold.py --register "$HOME/.local/share/Paradox Interactive/Stellaris/mod"
```

**Windows (PowerShell)**

```powershell
py -3 scaffold.py --register "$( [Environment]::GetFolderPath('MyDocuments') )\Paradox Interactive\Stellaris\mod"
```

1. В Paradox Launcher добавьте модули Beyond Limits в игровой набор. Для диагностики можно включить Tick Monitor.
2. Начните новую партию. Для сетевой игры используйте одинаковые версии, набор и порядок модов, сверьте контрольную сумму.
3. Откройте **Указы → Beyond Limits → Принять управление → Пределы уровней**. Общий предел — 1, 5 или 10. Для зданий, компонентов с оружием, флота, баз и исследований мегасооружений можно отдельно выбрать 1–10 дополнительных уровней. По умолчанию доступно 5.
4. В разделе **Дополнительные районы** установите предел для решений BL: +2, +4 или +6 на колонию. Настройки общие для всей партии.

При обновлении из ZIP замените папку `mods` целиком. Скрипт регистрации
создаёт только отсутствующие файлы. Если переместили проект, удалите старые
`bl_*.mod` этой установки из пользовательской папки `Stellaris/mod` и повторите регистрацию.

## Разработка

Основной генератор — `build.py`. Tick Monitor редактируется напрямую.
Для проверки нужна установленная игра. Пример для Linux:

```bash
export STELLARIS_DIR="$HOME/.local/share/Steam/steamapps/common/Stellaris"
python3 build.py
python3 check.py "$STELLARIS_DIR"
python3 package.py
```

Укажите свой путь к игре. `package.py` создаёт `Beyond-Limits.zip`.
Для пересборки иконок после `build.py` выполните `python3 tier_atlas.py`.
Нужны NumPy, Pillow и DejaVu Serif Bold. Из 24 исходных PNG в
`assets/vanilla-inspired/` скрипт создаёт атласы и 240 игровых DDS.
Для боевых компьютеров цвет обозначает роль, все десять вариантов имеют
уровень IV. Строка IV–XIII в большом атласе остаётся эскизом.

[Документация и план испытаний](MODS.MD) · [Workshop](workshop.md) · [Планы](next-steps.md) · [Игровые иконки](assets/vanilla-inspired/tiers/preview.png)

Сборка проверена на запуск до главного меню в Stellaris 4.6.2 под Linux.
Сетевая игра между Linux и Windows и совместимость со всеми DLC требуют проверки.
