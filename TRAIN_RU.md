# Дообучение Qwen3-1.7B на Manjaro

Основной запуск — Qwen3-1.7B. Проверка выбранной модели без GPU:
`bash run.sh config`. Для старой 0.6B используйте `bash run06.sh smoke`
и отдельный RUN_DIR. Не переносите адаптер между размерами модели.

Из корня распакованного архива или репозитория. Для Python 3.11 замените
python3.12 на python3.11. При отсутствии обоих можно использовать uv
(`uv venv --python 3.12 --seed .venv` вместо первой команды).
Используйте отдельное окружение, чтобы не конфликтовать с пакетами ROS.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cu128
python -m pip install -r requirements-train.txt
python -m pip check
python -c 'import torch; print(torch.__version__,torch.cuda.get_device_name(),torch.cuda.is_bf16_supported())'
```

При загрузке нужны PyPI, PyTorch и Hugging Face. Для RTX 5060 Ti выбран
CUDA 12.8. Проверьте драйвер и видимость GPU через nvidia-smi. Если
пакеты уже установлены в отдельной среде, сначала проверьте её.
В Git отсутствуют генерируемые JSONL. При чистой установке run.sh
создаст их сам. После обновления старого клона выполните
`python -m pddl_llm.generate`. В новом архиве данные готовы.

## Порядок запуска

```bash
export RUN_DIR=runs/q17-v05
bash run.sh smoke
bash run.sh train
```

Smoke делает только два шага оптимизатора и проверяет повторную загрузку
адаптера. Это проверка запуска, оценивать точность по ней нельзя.
В train сначала выполняются замеры базовой модели. До первого шага обучения
нужно дождаться генерации ответов для 1749 команд. Затем идут две эпохи
с эффективным батчем 16, 1875 шагов на эпоху. NF4, BF16, rank 16, alpha 32,
LR 0.0001, контекст 2048. В функцию потерь попадают только ответ и EOS.
Выбирается контрольная точка с наименьшим validation loss. Затем те же
замеры выполняются с адаптером. Полученные веса находятся в
`$RUN_DIR/train/adapter` и требуют исходной модели Qwen/Qwen3-1.7B.
При нехватке VRAM задайте batch_size=1 и gradient_accumulation=16 в
configs/qwen3_1.7b.json. Не запускайте разные эксперименты в одном каталоге.

Для продолжения после сбоя укажите реально существующую контрольную точку:
```bash
python -m pddl_llm.train --config configs/qwen3_1.7b.json --output "$RUN_DIR/train" --resume "$RUN_DIR/train/checkpoint-1875"
```
Эта команда продолжает только обучение. Отдельные измерения запускаются
через pddl_llm.benchmark, как в README.

## Как понять, принесла ли пользу аугментация

Опционально, это два дополнительных запуска. Держите последовательность
примеров предыдущей версии неизменной в первых 21 000 строках.
```bash
STEPS=1000 bash run.sh ablate
```
Сравните original-stress и augmented-stress, затем original-validation и
augmented-validation. Одинаковый бюджет шагов и размер батча, одинаковый
seed, фиксированная последняя точка. Равенство числа токенов не гарантируется.
Смотрите group_exact, goal_exact_on_ok, false_accept_rate и
unnecessary_clarify_on_ok в report.json. Высокий group_exact при ухудшении
валидации может означать переобучение на шаблонах. 30 групп дают грубую
оценку. Разберите ошибки по predictions.jsonl, особенно ошибочные разрешения
и подмены объектов. Результат oracle — только самопроверка метрик.

Финальное сравнение исходной модели и полного адаптера после выбора настроек:
```bash
bash run.sh final
```
Не используйте test для подбора гиперпараметров. До запуска на роботе
проверьте реальные голосовые команды и ограничения планировщика отдельно.

### Ошибка CUDA: `libbitsandbytes_cuda132.so` не найден

На RTX 5060 Ti под Manjaro проверена связка PyTorch `2.16.0+cu132`, bitsandbytes `0.49.2`. PyTorch сообщает CUDA 13.2, но в установленном bitsandbytes есть бинарник CUDA 13.0, а `libbitsandbytes_cuda132.so` отсутствует. Используйте прежнее окружение и проверьте наличие совместимого бинарника:

```bash
source ../.venv-train/bin/activate
python -c 'import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())'
ls "$VIRTUAL_ENV"/lib/python3.12/site-packages/bitsandbytes/libbitsandbytes_cuda*.so
export BNB_CUDA_VERSION=130
python -m bitsandbytes
```

Если есть `libbitsandbytes_cuda130.so` и диагностика заканчивается `SUCCESS!`, запускайте обучение в том же терминале. Переустанавливать PyTorch не требуется. Для другой версии CUDA выбирайте только совместимый установленный бинарник; если совпадающий уже имеется, override не нужен. [Документация bitsandbytes](https://huggingface.co/docs/bitsandbytes/main/nonpytorchcuda).

## Дообучение под формат робота (nl_goal)

Модель учится на том же промпте, что nl_goal даёт ей на роботе (объекты с ASCII-метками,
команда с разметкой `[=метка]`, ответ `(and ...)` или `NONE`). Промпты строит код самого
nl_goal: утилита `nl_prompt` из robot_planner (`feature/map-planning`).

```sh
cd ~/projects/promwad/Beerbot/ai/pddl_llm_dataset && git pull
# 1. nl_prompt из robot_planner (g++, nlohmann-json; ROS не нужен)
scripts/build_nl_prompt.sh /mnt/raid/projects/promwad/Beerbot/beerbot_ws/robot_planner-humble-fix
# 2. датасет (JSONL нет в git) и перевод в формат робота
python -m pddl_llm.generate
python -m pddl_llm.runtime --nl-prompt build/nl_prompt \
    --robot-domain /mnt/raid/projects/promwad/Beerbot/beerbot_ws/robot_planner-humble-fix/pddl/domain.pddl \
    --out dataset/runtime
# 3. обучение (~1 ч на RTX 5060 Ti, 11.8 ГБ видеопамяти); torch с CUDA 13.x требует:
export BNB_CUDA_VERSION=130
../.venv-train/bin/python -m pddl_llm.train --config configs/qwen3_1.7b_runtime.json \
    --data dataset/runtime --output ../runs/qwen3_1.7b_runtime_v2
# 4. оценка (без грамматики, жадно): отложенные домены, новые формулировки робота, реальные фразы
for D in validation robot_eval robot_eval_i18n robot_eval_newmap robot_real; do
  ../.venv-train/bin/python -m pddl_llm.runtime_eval --model ../Qwen3-1.7B \
      --adapter ../runs/qwen3_1.7b_runtime_v2/adapter --data dataset/runtime/$D.jsonl \
      --out ../runs/eval/v2-$D.json 2>/dev/null | tail -1
done
```

Карты в фразах робота случайные: помещения разных типов (офис, дом, школа, склад,
магазин, ресторан, цех, улица), 2–10 зон, нумерованные и именные зоны-«соседи»
(«класс 3» и «класс 7», «переговорка Орион»), разные схемы id (zone_N, room_N, loc N…),
зарядка под любым именем, «база» — только выученный синоним. Нужен robot_planner >= 0808d7f.

Наборы: `train` (~16.3 тыс.: строки датасета на en/ru/sr + 5000 фраз робота на русском из
`pddl_llm/robot_phrases.py` + 3000 фраз робота на en/sr/pl/lv/de и 2400 фраз домена
«офисный сервис» (отнести вещь человеку/в комнату, открыть дверь, включить свет,
сфотографировать) на шести языках из `pddl_llm/robot_phrases_i18n.py`), `robot_eval_i18n`
(200 фраз робота на en/sr/pl/lv/de по шаблонам, которых нет в обучении),
`robot_eval_newmap` (250 фраз на шести языках в больнице и отеле — таких помещений в
обучении нет: проверка, что модель читает список объектов, а не помнит одну карту),
`validation`/`test` (отложенные домены), `robot_eval` (200 фраз робота по шаблонам, которых
нет в обучении), `robot_real` (фразы, которые операторы писали роботу). Первый адаптер
(`../runs/qwen3_1.7b_runtime`, до v2-фраз): validation 83.6%, 15 команд робота 15/15.
Реальные фразы с робота копятся в `~/.ros/robot_planner/nl_log.jsonl` (nl_goal).
