# Эхо спальных районов · серия 01

Немой 3D-видеоряд на 50 секунд. 1080 × 1920, 30 кадров/с, Eevee Next.

| Время | Кадры | Монтаж |
| --- | --- | --- |
| 00:00–00:15 | 1–450 | Кладовка, Димон и Серёга. Крупный план кассеты и карандаша. |
| 00:15–00:35 | 451–1050 | Монтажная склейка с катушки на люк. Двор, гаражи, доска у подъезда. |
| 00:35–00:50 | 1051–1500 | Молодой Вован с гитарой, затем отлёт от лавки над двором. |

## Локальный рендер

Нужны Blender 4.2 или новее, Python 3.9+, FFmpeg с libx264 и FFprobe. Blender и FFmpeg можно указать по абсолютным путям. Для кириллицы скрипт ищет DejaVu Sans Bold в Linux, Arial Bold в Windows и macOS. Другой локальный TTF/OTF можно передать через параметр шрифта. Сборка упаковывает шрифт в сцену.

    python scripts/render_ep01.py
    python scripts/render_ep01.py --blender /path/to/blender --font /path/to/Cyrillic-Bold.ttf

Скрипт собирает временную сцену Blender, рендерит 1500 кадров и проверяет выходной файл через FFprobe. Готовый MP4 сохраняется как out/episode_01_video.mp4. Параметр --samples задаёт число сэмплов Eevee.

Чтобы открыть только сцену в Blender, соберите её отдельно. Параметр --font обязателен для прямого запуска сборки.

    blender -b --factory-startup --python-exit-code 1 --python scripts/build_ep01.py -- --output out/episode_01.blend --font /path/to/Cyrillic-Bold.ttf

GitHub Actions запускает рендер при пуше в main и по запросу. Готовый MP4 доступен в Artifacts. Если его размер строго меньше 95 000 000 байт, workflow публикует его в main. При новом пуше во время рендера публикация более ранней версии пропускается.

## Референсы

- [scurest/blender-ps1-shader](https://github.com/scurest/blender-ps1-shader) — ступенчатая палитра материалов в духе PlayStation.
- [Fernando Lopez, Low Poly Character Maker](https://github.com/fernandolv33/lowpoly-chmaker) — модульная конструкция низкополигональных персонажей и вариации одежды.
- [josauder/procedural_city_generation](https://github.com/josauder/procedural_city_generation) — процедурные повторяющиеся фасады, оконные сетки и планировка двора.

Геометрия, материалы и анимация созданы скриптами этой серии. Внешние модели, изображения и аддоны для рендера не требуются.
