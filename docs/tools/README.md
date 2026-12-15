# Инструменты пакета jazz-maps

Скрипты здесь — операционная память для пересадки/распаковки карт. Не удалять после сессии.

| Скрипт | Назначение | Вход | Выход | Idempotent |
| --- | --- | --- | --- | --- |
| `_extract_vanilla_map_hpk.py` | Распаковать Haemimont `.hpk` карты (аналог CopyMapFiles без редактора) | `pack.hpk`, dest dir | файлы карты | да, перезаписывает dest |
| `graft_map_folder.py` | Пересадить папку карты на существующий dest id, не теряя xor/debug | source folder → `Maps/<destId>` | все файлы источника; `mapdata.lua` id/`ModMapPath`/Comment; `markers.debug.lua` `map=` | да, копирует заново |
| `validate_sector_graph.py` | Проверить граф 512 секторов, порты, симметрию барьеров/дорог и контракт Эрни/шорткатов | `items.lua`, `metadata.lua` | отчёт в stdout (и опц. `--json`), exit code 0/1 | да, только чтение |
| `audit_tactical_entrances.py` | Сверить тактические маркеры входов/выходов (`ExitZoneInteractable`, `Entrance`, `BorderArea`) по всем 279 картам с глобальным графом (поддерживает plain Lua, Lua 5.3 bytecode и опц. `--ja3-packs`) | `items.lua`, `Maps/*/objects.lua` | сводка в stdout (и опц. `--json` / `--md`) | да, только чтение |
| `render_sector_map.py` | Отрисовать карту Grand Chien 3.0 с сеткой, названиями, переходами, барьерами, портами, POI, слоем тактических входов и легендой | `items.lua`, `Images/GrandChien2.png`, `Maps/*/objects.lua` | `.tmp/GrandChien_sectors_full_8192x4396.png`, `.tmp/GrandChien_sectors_4096x2198.jpg`, `.tmp/GrandChien_ernie_crop_1to1.png` | да, перезаписывает `.tmp/` |

Пересадка A21/A21U/A22/M18 (ванильные A6, A6U, A7, G16):

```text
python docs/tools/graft_map_folder.py --src-root <folder-with-source-map-ids>
```

Один слот:

```text
python docs/tools/graft_map_folder.py --src <source-map-folder> --dest Maps\<destId> --sector A21
```

`objects.lua` и grids копируются байт-в-байт. Геометрию после этого не править с диска — Save map в F3.
