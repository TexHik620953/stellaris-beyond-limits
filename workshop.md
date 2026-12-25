# Beyond Limits — Steam Workshop

Stellaris, App ID `281990`. Открытая бета 0.6.1.

Версия 0.6.0 расширяет Buildings до 41 ветки.
В ходе бета-теста проверить в партии выбор черт после уровня 10, кольцо III,
прокрутку традиций с UI Overhaul Dynamic и без него, пять проектов кораблей
и определение модулей в Settings. В сетевой игре сверить наборы и контрольные суммы.
[Коллекция из 15 модулей](https://steamcommunity.com/sharedfiles/filedetails/?id=3862577126).
[Tick Monitor отдельно](https://steamcommunity.com/sharedfiles/filedetails/?id=3862576391). Settings рекомендован для
настройки партии. Без него действуют значения по умолчанию в новой игре.
Перед заявлением о независимости проверить каждый модуль отдельно.

## Страницы модулей

[Settings](https://steamcommunity.com/sharedfiles/filedetails/?id=3862575152) ·
[Weapons](https://steamcommunity.com/sharedfiles/filedetails/?id=3862575564) ·
[Ship Systems](https://steamcommunity.com/sharedfiles/filedetails/?id=3862575672) ·
[Buildings](https://steamcommunity.com/sharedfiles/filedetails/?id=3862575786) ·
[Districts](https://steamcommunity.com/sharedfiles/filedetails/?id=3862575885) ·
[Planetary Engineering](https://steamcommunity.com/sharedfiles/filedetails/?id=3862575950) ·
[Fleets](https://steamcommunity.com/sharedfiles/filedetails/?id=3862576023) ·
[Starbases](https://steamcommunity.com/sharedfiles/filedetails/?id=3862576098) ·
[Megastructures](https://steamcommunity.com/sharedfiles/filedetails/?id=3862576176) ·
[Repeatable Research](https://steamcommunity.com/sharedfiles/filedetails/?id=3862576242) ·
[Administration](https://steamcommunity.com/sharedfiles/filedetails/?id=3862576324) ·
[Leaders](https://steamcommunity.com/sharedfiles/filedetails/?id=3862846460) ·
[Orbital Infrastructure](https://steamcommunity.com/sharedfiles/filedetails/?id=3862846542) ·
[Traditions](https://steamcommunity.com/sharedfiles/filedetails/?id=3862849497) ·
[Ship Sections](https://steamcommunity.com/sharedfiles/filedetails/?id=3862846622)

## Описание коллекции

**RU** — Beyond Limits продолжает развитие империи после последних
ванильных технологий Stellaris 4.6. Выберите нужные модули или установите
коллекцию целиком. По умолчанию открывается до пяти дополнительных ступеней.
Для настройки откройте «Указы → Beyond Limits → Принять управление».
Параметры общие для галактики. Поддерживаются русский и английский языки.

**EN** — Beyond Limits extends progression beyond the final vanilla
technologies in Stellaris 4.6. Choose individual modules or subscribe to the
collection. Up to five additional tiers are available by default. Open
Edicts → Beyond Limits → Claim control to configure galaxy-wide settings.
Available in English and Russian.

## Описания и иллюстрации

Полные тексты RU/EN: [catalog.md](catalog.md). `python3 catalog.py` собирает
изображения из игровых DDS и обложек. Для каждой страницы использовать
`assets/catalog/<ключ>.png` в галерее и `catalog.steam(ключ, URL_изображения)`
для BBCode. При обновлении сохранять ID и заменять только свою карточку.
Для Buildings используйте `assets/catalog/buildings.jpg`: полный PNG
для GitHub превышает ограничение Steam на размер иллюстрации в 1 МБ.

## Краткие описания для страниц

Заголовок брать из `name` в `mods/bl_<ключ>/descriptor.mod`.

| Ключ | RU | EN |
|---|---|---|
| core | Настройки партии через указ. Выбор модулей, пределов исследований и доступа ИИ. | Configure modules, tier limits and AI research through an edict. |
| weapons | Продолжение веток корабельного оружия, включая лазеры, ракеты и артиллерию. | Extend ship weapon lines including lasers, missiles and artillery. |
| systems | Новые ступени брони, щитов, реакторов, сенсоров и двигателей. Боевые компьютеры IV. | Upgrade armor, shields, reactors, sensors and thrusters. Includes tier IV combat computers. |
| buildings | 41 ветка, включая здания Космогенеза. | 41 upgrade paths including Cosmogenesis buildings. |
| leaders | Лидеры до 20 уровня, новые черты и исследования. | Level 20 leaders, new traits and research. |
| rings | Пять зданий для колец III. | Five tier III orbital ring buildings. |
| traditions | 11 деревьев и 13 бонусов стремления. | 11 trees and 13 ascension perks. |
| sections | Пять секций с дополнительным вооружением и вспомогательной ячейкой. | Five sections with extra weapons and an auxiliary slot. |
| districts | Планировка районов: до шести дополнительных мест на подходящих колониях. | District planning adds up to six extra district slots on eligible colonies. |
| worlds | Решения для расширения планет, сегментов кольца и сред обитания. | Decisions to expand planets, ring segments and habitats. |
| fleets | Исследования вместимости флота и лимита командования. | Research naval capacity and fleet command limit upgrades. |
| stations | Увеличивает лимит звёздных баз и вместимость оборонительных платформ. | Expand starbase capacity and defense platform capacity. |
| mega | Улучшения существующих мегасооружений и исследования параллельного строительства. | Upgrade existing megastructures and research parallel construction. |
| research | Повторяемые исследования производства энергии, сплавов и единства от рабочих мест. | Repeatable research for energy, alloys and unity from jobs. |
| administration | Галактический координационный узел и исследования размера империи. | Build the Galactic Coordination Hub and research empire size reductions. |
| debug | Диагностика хода игры. Внешний анализатор `monitor.py` доступен в репозитории отдельно. | Tick diagnostics. The optional external log analyzer `monitor.py` is available separately in the repository. |

Общий блок для страниц:

> RU: Для первого теста начните новую партию. В сетевой игре сверяйте версии,
> порядок модов и контрольные суммы. Не включайте одновременно локальную
> копию и подписку. Для отдельных веток требуется доступ к исходным технологиям и DLC.
>
> EN: Start a new game for testing. In multiplayer, match versions, load order
> and checksums. Do not enable both local and Workshop copies. Some paths
> require the corresponding base technologies and DLC.

Ссылка для отчётов: https://github.com/TexHik620953/stellaris-beyond-limits/issues

## Проверки перед обновлением

1. Запустить `python3 check.py "$STELLARIS_DIR"` и `python3 workshop.py`.
   Вторая команда проверяет локальные папки, версии, ID, обложки и локализацию.
   Она не обращается в Steam. Отсутствие ID в файле не исключает существования
   страницы: сверить свои опубликованные работы вручную.
2. Проверить права и правила публикации Paradox и Steam, особенно для
   `bl_buildings/common/buildings/zz_bl_links.txt`: там воспроизведены
   определения 41 здания игры для изменения `upgrades`. Указать конфликты
   с другими модами, меняющими те же ключи (см. `MODS.MD`).
3. Пройти в новой партии: открытие каждой страницы настроек, пределы 1/5/10,
   отдельное значение 3, наследование, все профили, сохранение и загрузка.
   Проверить изменение +6 → +2 без потери уже полученных мест. Для Administration
   проверить постановку и отмену чертежа, повторную закладку и завершение узла.
4. Отдельно проверить минимальные DLC для каждой ветки. Не указывать
   неподтверждённые зависимости или гарантии сетевой совместимости.

## Обновление

1. После согласования публикации зарегистрировать локальные моды через
   `scaffold.py --register` (см. README). В лаунчере проверить путь и версию
   внешнего `.mod`: скрипт не перезаписывает существующие файлы.
2. Сначала выбрать Settings в разделе загрузки модов Paradox Launcher.
   Источник — папка `mods/bl_core`, превью — её `thumbnail.png`. Не загружать
   весь репозиторий или ZIP. Проверить видимость до отправки.
3. Записать выданный ID и URL страницы, проверить соответствие `remote_file_id`
   в локальных дескрипторах. Для следующих версий обновлять ту же страницу.
   Сверять ID после смены компьютера или восстановления файлов из Git.
4. Проверить подписку без локальной копии в наборе, затем тестовое обновление
   того же ID. Повторить для остальных согласованных модулей. Для совместной
   проверки дать тестерам доступ, проверить Linux и Windows, загрузку сохранения,
   повторное подключение, контрольную сумму и отсутствие рассинхронизации.
5. Сверить состав коллекции и обновить требования DLC, известные конфликты и историю версий.
