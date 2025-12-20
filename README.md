
1) Подготовка окружения (1 раз)
Проверка Python
python3 --version

Установка зависимости
python3 -m pip install --user requests


Если pip пишет предупреждения про PATH — это нормально. Главное, чтобы было Successfully installed requests ....

2) Где должен лежать файл

Положи ena_fetch.py в папку проекта, например:

Metagen/
  ena_fetch.py


Перейди в эту папку:

cd /Users/ars/Desktop/informa/SNK/Metagen

3) Как запускать (CLI)

Формат команды:

python3 ena_fetch.py "<текстовый запрос>" <кол-во_образцов> -o <папка_вывода>

Примеры для задания (по 20 образцов)

Forest soil

python3 ena_fetch.py "forest soil metagenome" 20 -o forest


Desert soil

python3 ena_fetch.py "desert soil metagenome" 20 -o desert


Rainforest soil

python3 ena_fetch.py "rainforest soil metagenome" 20 -o rainforest


Если нужно более “метагеномно” и обычно лучше выдача — добавляй shotgun:

python3 ena_fetch.py "desert soil shotgun metagenome" 20 -o desert

4) Что будет на выходе

В указанной папке появятся файлы вида:

для paired-end:

SRRxxxxxx_1.fastq.gz

SRRxxxxxx_2.fastq.gz

для single-end:

SRRxxxxxx.fastq.gz

Пример структуры:

forest/
  SRR...._1.fastq.gz
  SRR...._2.fastq.gz
  ...

5) Как понять, что “не зависло”

FASTQ-файлы могут быть большими. Пока идёт скачивание, терминал может долго не печатать ничего кроме строки [dl] ....

Проверить рост файла можно так (в другом окне терминала):

ls -lh forest/


или для конкретного файла:

du -h forest/SRRXXXXXXX_1.fastq.gz


Если размер растёт — всё ок.

6) Как ограничить размер файлов

В скрипте используется фильтрация по read_count (количество ридов).
Если стоит условие:

if read_count <= 2_000_000:


то выбираются сравнительно небольшие прогоны, и файлы обычно заметно меньше.

Если нужно ещё меньше:

1 000 000 ридов:

if read_count <= 1_000_000:


Если можно чуть больше (чтобы легче находилось 20 образцов):

5 000 000 ридов:

if read_count <= 5_000_000:

7) Если загрузка прервалась

Остановить можно Ctrl + C.

Потом запусти ту же команду ещё раз.
Скрипт пропустит уже скачанные файлы (если у тебя в download() есть проверка if os.path.exists(fname): [skip]).
