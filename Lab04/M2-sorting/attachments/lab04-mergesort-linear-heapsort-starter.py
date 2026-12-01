#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 4. MergeSort, Counting, Radix и HeapSort: оценка производительности — стартовая заготовка.

Заготовка — это каркас, а не решение: заполните все TODO самостоятельно
в соответствии с КИМ-04 и правилами использования генеративного ИИ
(docs/ai-verification.md). QuickSort перенесите из собственной ЛР 3.

Запуск: python lab04-mergesort-linear-heapsort-starter.py --variant N
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path
import random
import statistics
import sys
import time
import traceback

# ---------------------------------------------------------------------------
# 1. Сортировки (реализуются вручную; sorted() используется только как эталон)
# ---------------------------------------------------------------------------


def merge(left: list, right: list, key) -> list:
    """Стабильное слияние двух отсортированных списков в новый список.

    Стабильность: при равенстве ключей элемент из left идёт раньше.
    Сложность: O(n + m), где n = len(left), m = len(right) — один проход по обоим спискам.
    """
    out = []
    i, j = 0, 0
    while i < len(left) and j < len(right):
        # <= (а не <) — условие стабильности: при равных ключах left идёт раньше
        if key(left[i]) <= key(right[j]):
            out.append(left[i])
            i += 1
        else:
            out.append(right[j])
            j += 1
    out.extend(left[i:])
    out.extend(right[j:])
    return out


def merge_sort(a: list, key=lambda x: x) -> list:
    """MergeSort: возвращает новый отсортированный список.

    Сложность: O(n log n) в худшем/среднем/лучшем случае.
    Обоснование: список делится пополам log₂(n) раз, на каждом уровне рекурсии
    суммарная стоимость слияний O(n). Итого: O(n log n).
    Память: O(n) в пике (одновременно живут O(n) элементов половин и результата);
    суммарно за время работы выделяется O(n log n) элементов.
    """
    if len(a) <= 1:
        return a[::]
    mid = len(a) // 2
    left = merge_sort(a[:mid], key)
    right = merge_sort(a[mid:], key)
    return merge(left, right, key)


def _stable_counting_pass(items: list, key, k: int) -> list:
    """Один устойчивый проход сортировки подсчётом по целым ключам [0, k).

    Возвращает новый список; при равных ключах сохраняет исходный порядок.
    Время O(len(items) + k), дополнительная память O(len(items) + k).
    """
    count = [0] * k
    for item in items:
        count[key(item)] += 1
    # Префиксные суммы: count[d] — правая граница блока ключа d в выходе
    for d in range(1, k):
        count[d] += count[d - 1]
    out = [None] * len(items)
    # Расстановка с конца: только так равные ключи сохраняют исходный порядок
    for item in reversed(items):
        d = key(item)
        count[d] -= 1
        out[count[d]] = item
    return out


def counting_sort(a: list[int], key_max: int) -> list[int]:
    """Устойчивая сортировка подсчётом: ключи — целые из диапазона [0, key_max].

    Схема: массив счётчиков -> префиксные суммы -> расстановка с конца.
    Время: O(n + k), память: O(n + k), где n = len(a), k = key_max + 1.
    Ограничение: k должно быть сопоставимо с n; при широком диапазоне ключей
    (например, 10^9) счётчики не помещаются в память и алгоритм теряет смысл.
    """
    if not a:
        return []
    if key_max < 0:
        raise ValueError("key_max должен быть неотрицательным")
    for x in a:
        if not 0 <= x <= key_max:
            raise ValueError(f"ключ {x} вне диапазона [0, {key_max}]")
    return _stable_counting_pass(a, key=lambda x: x, k=key_max + 1)


def radix_sort_lsd(a: list[int]) -> list[int]:
    """RadixSort LSD по десятичным разрядам, неотрицательные целые.

    Поверх устойчивой поразрядной counting-сортировки: от младшего разряда
    к старшему. Время O(d * (n + 10)), память O(n + 10), где d — число
    десятичных разрядов максимального ключа (d = floor(log10(max)) + 1).
    Внутренний проход обязан быть устойчивым: при равной текущей цифре
    элементы должны остаться в порядке, заданном предыдущими (младшими)
    разрядами, иначе результат предыдущих проходов теряется.
    """
    if not a:
        return []
    for x in a:
        if x < 0:
            raise ValueError(f"radix_sort_lsd поддерживает только неотрицательные ключи, получено {x}")
    out = list(a)
    exp = 1
    max_value = max(out)
    while max_value // exp > 0:
        out = _stable_counting_pass(out, key=lambda x: (x // exp) % 10, k=10)
        exp *= 10
    return out


def sift_down(a: list[int], i: int, n: int) -> None:
    """Просейка вниз элемента i в куче a[0:n] (max-heap), на месте.

    Время O(log n) — не более глубины кучи; память O(1).
    """
    while True:
        largest = i
        left = 2 * i + 1
        right = 2 * i + 2
        if left < n and a[left] > a[largest]:
            largest = left
        if right < n and a[right] > a[largest]:
            largest = right
        if largest == i:
            return
        a[i], a[largest] = a[largest], a[i]
        i = largest


def build_max_heap(a: list[int]) -> None:
    """Строит max-кучу на месте за O(n): просейки снизу вверх от n//2 - 1."""
    n = len(a)
    for i in range(n // 2 - 1, -1, -1):
        sift_down(a, i, n)


def heap_sort(a: list[int]) -> None:
    """HeapSort in-place: сортирует список a на месте, без вспомогательного массива.

    Схема: построение max-кучи просейками вниз (снизу вверх, O(n)),
    затем обмен вершины с последним элементом и просейка. Сложность:
    O(n log n) в среднем и худшем; верхняя оценка O(n log n) для всех входов.
    На полностью равных ключах эта версия работает за Θ(n); память O(1).
    """
    n = len(a)
    build_max_heap(a)
    for end in range(n - 1, 0, -1):
        # Максимум кучи — в позицию end; граница кучи уменьшается на 1
        a[0], a[end] = a[end], a[0]
        sift_down(a, 0, end)


def quick_sort(a: list, rng: random.Random | None = None) -> list:
    """QuickSort с рандомизацией опорного элемента (из ЛР 3).

    Опорный элемент выбирается через rng.randrange; возвращает новый список.
    Ожидаемая сложность: в среднем O(n log n), в худшем O(n²).
    """
    if rng is None:
        rng = random.Random()
    to_sort = a[::]

    def partition(lo: int, hi: int) -> int:
        pivot_idx = rng.randrange(lo, hi)
        to_sort[pivot_idx], to_sort[hi - 1] = to_sort[hi - 1], to_sort[pivot_idx]
        pivot = to_sort[hi - 1]
        i = lo
        for j in range(lo, hi - 1):
            if to_sort[j] <= pivot:
                to_sort[i], to_sort[j] = to_sort[j], to_sort[i]
                i += 1
        to_sort[i], to_sort[hi - 1] = to_sort[hi - 1], to_sort[i]
        return i

    # Явный стек диапазонов [lo, hi) для обработки
    stack = [(0, len(to_sort))]
    while stack:
        lo, hi = stack.pop()
        if hi - lo <= 1:
            continue
        p = partition(lo, hi)
        # Сначала больший диапазон — чтобы стек рос логарифмически (O(log n) памяти)
        left_size = p - lo
        right_size = hi - p - 1
        if left_size < right_size:
            stack.append((p + 1, hi))
            stack.append((lo, p))
        else:
            stack.append((lo, p))
            stack.append((p + 1, hi))

    return to_sort


# ---------------------------------------------------------------------------
# 2. Верификация: инварианты + сверка с эталоном sorted()
#    (шаги 1–3 методики docs/ai-verification.md)
# ---------------------------------------------------------------------------


class SelfCheckError(Exception):
    """Нарушен контракт или инвариант реализации."""


def expect(condition: bool, message: str) -> None:
    """Явная проверка вместо assert: assert-ы исчезают при запуске python -O."""
    if not condition:
        raise SelfCheckError(message)


def heap_sorted(a: list[int]) -> list[int]:
    """heap_sort сортирует на месте: проверяется тот список, который ему передали."""
    buf = list(a)
    heap_sort(buf)
    return buf


# Каждая функция возвращает отсортированный список; ключи — целые из [0, 999].
SORTS = {
    "merge_sort": lambda a: merge_sort(a),
    "counting_sort": lambda a: counting_sort(a, key_max=999),
    "radix_sort_lsd": lambda a: radix_sort_lsd(a),
    "heap_sort": lambda a: heap_sorted(a),
    "quick_sort": lambda a: quick_sort(a),
}


def check_sort(fn) -> None:
    """Граничные случаи, инварианты сортировки и сверка с эталоном sorted()."""
    boundary = [
        [],                    # пустой массив
        [7],                   # один элемент
        [0],                   # нулевой ключ
        [5, 5, 5],             # все элементы равны
        [1, 2, 3, 4, 5],       # уже отсортирован
        [5, 4, 3, 2, 1],       # обратный порядок
    ]
    for a in boundary:
        res = fn(list(a))
        expect(isinstance(res, list), f"на {a} возвращён {type(res).__name__}, а не список")
        expect(res == sorted(a), f"на {a} получено {res}, ожидалось {sorted(a)}")

    # Случайные тесты: инвариант перестановки + сверка с эталоном
    rng = random.Random(0)
    for _ in range(200):
        a = [rng.randint(0, 999) for _ in range(rng.randint(0, 60))]
        res = fn(list(a))
        expect(sorted(res) == sorted(a), f"не перестановка входа {a}: получено {res}")
        expect(res == sorted(a), f"расходится с sorted() на {a}: получено {res}")


def check_merge_stability() -> None:
    """Стабильность слияния на парах (ключ, порядковый номер): эталон sorted() стабилен,
    поэтому при равных ключах порядок номеров обязан совпасть."""
    rng = random.Random(0)
    pairs = [(rng.randint(0, 5), i) for i in range(100)]
    got = merge_sort(pairs, key=lambda p: p[0])
    expect(got == sorted(pairs, key=lambda p: p[0]),
           "merge_sort нестабилен: при равных ключах нарушен исходный порядок номеров")


def check_heap_property_after_build() -> None:
    """После построения кучи: перестановка входа + a[parent] >= a[child]."""
    rng = random.Random(0)
    for _ in range(100):
        a = [rng.randint(-1000, 1000) for _ in range(rng.randint(0, 80))]
        h = list(a)
        build_max_heap(h)
        expect(sorted(h) == sorted(a), f"build_max_heap не перестановка входа {a}")
        for i in range(len(h)):
            for child in (2 * i + 1, 2 * i + 2):
                if child < len(h):
                    expect(h[i] >= h[child],
                           f"нарушено свойство max-кучи: a[{i}]={h[i]} < a[{child}]={h[child]}")


def check_radix_pass_stability() -> None:
    """Устойчивость одного поразрядного прохода: при равной цифре — исходный порядок."""
    rng = random.Random(0)
    pairs = [(rng.randint(0, 999), i) for i in range(200)]
    got = _stable_counting_pass(pairs, key=lambda p: (p[0] // 10) % 10, k=10)
    last_index: dict[int, int] = {}
    for value, index in got:
        digit = (value // 10) % 10
        expect(index > last_index.get(digit, -1),
               f"поразрядный проход неустойчив: цифра {digit}, индексы нарушены")
        last_index[digit] = index


def check_input_validation() -> None:
    """Некорректные ключи отвергаются явной ошибкой, а не портят результат."""
    try:
        counting_sort([1], key_max=0)
    except ValueError:
        pass
    else:
        raise SelfCheckError("counting_sort принял ключ вне диапазона [0, key_max]")
    try:
        radix_sort_lsd([-1])
    except ValueError:
        pass
    else:
        raise SelfCheckError("radix_sort_lsd принял отрицательный ключ")


def check_wide_keys_and_negatives() -> None:
    """RadixSort на широком диапазоне и HeapSort на отрицательных ключах."""
    rng = random.Random(0)
    for _ in range(100):
        a = [rng.randint(0, 10**9) for _ in range(rng.randint(0, 60))]
        expect(radix_sort_lsd(a) == sorted(a),
               f"radix_sort_lsd расходится с sorted() на {a}")
        b = [rng.randint(-1000, 1000) for _ in range(rng.randint(0, 60))]
        h = list(b)
        heap_sort(h)
        expect(h == sorted(b), f"heap_sort расходится с sorted() на {b}")


def self_check() -> None:
    """Все проверки по разделам; при любой ошибке замеры не выполняются."""
    # fn=fn фиксирует функцию текущего шага цикла (иначе все лямбды увидят последнюю)
    checks = [(name, lambda fn=fn: check_sort(fn)) for name, fn in SORTS.items()]
    checks.append(("стабильность merge_sort", check_merge_stability))
    checks.append(("свойство кучи после построения", check_heap_property_after_build))
    checks.append(("устойчивость поразрядного прохода", check_radix_pass_stability))
    checks.append(("валидация ключей", check_input_validation))
    checks.append(("широкие ключи radix и отрицательные ключи heap",
                   check_wide_keys_and_negatives))
    failed = 0
    print("self_check:")
    for name, check in checks:
        try:
            check()
        except NotImplementedError as err:
            where = traceback.extract_tb(err.__traceback__)[-1].name
            print(f"  {name}: не реализовано — {where} (TODO)")
            failed += 1
        except SelfCheckError as err:
            print(f"  {name}: ОШИБКА — {err}")
            failed += 1
        except Exception:  # noqa: BLE001 — падение реализации тоже результат проверки
            print(f"  {name}: ИСКЛЮЧЕНИЕ")
            traceback.print_exc(file=sys.stdout)
            failed += 1
        else:
            print(f"  {name}: OK")
    if failed:
        raise SystemExit(f"self_check: не пройдено разделов — {failed}; "
                         f"замеры выполняются только после всех проверок.")
    print("self_check: OK")


# ---------------------------------------------------------------------------
# 3. Бенчмарк (методика — docs/reproducibility.md)
# ---------------------------------------------------------------------------

SIZES = [1_000, 3_000, 10_000, 30_000, 100_000]
REPEATS = 5
SMALL_KEY_MAX = 100        # узкий диапазон: counting уместен
WIDE_KEY_MAX = 10**9       # широкий диапазон: counting теряет смысл (обсудить в отчёте)


def make_datasets(rng: random.Random, n: int) -> dict[str, list[int]]:
    """Массивы разных распределений и диапазонов ключей для размера n."""
    almost = list(range(n))
    for _ in range(max(1, n // 100)):  # ~1 % случайных обменов
        i, j = rng.randrange(n), rng.randrange(n)
        almost[i], almost[j] = almost[j], almost[i]
    return {
        "random_wide": [rng.randint(0, WIDE_KEY_MAX) for _ in range(n)],
        "random_small": [rng.randint(0, SMALL_KEY_MAX) for _ in range(n)],
        "sorted": list(range(n)),
        "reversed": list(range(n, 0, -1)),
        "almost_sorted": almost,
    }


def bench(fn, data: list[int]) -> float:
    """Медиана времени fn на копии data по REPEATS запускам, с прогревом.

    Каждый запуск получает свежую копию: сортировка на месте не должна
    превращать последующие запуски в сортировку уже отсортированного массива.
    """
    fn(list(data))  # прогрев — не учитывается
    times = []
    for _ in range(REPEATS):
        buf = list(data)
        t0 = time.perf_counter()
        fn(buf)
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def log_log_slope(points: list[tuple[int, float]]) -> float:
    """Наклон прямой в осях (log n, log t) — эмпирическая оценка показателя степени."""
    xs = [math.log10(n) for n, _ in points]
    ys = [math.log10(t) for _, t in points]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    return (sum((x - mx) * (y - my) for x, y in zip(xs, ys))
            / sum((x - mx) ** 2 for x in xs))


def plot_results(plot_data: dict[str, dict[str, list[tuple[int, float]]]]) -> None:
    """Строит log-log графики времени по каждому распределению."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("\nmatplotlib не установлен — графики пропущены "
              "(pip install -r requirements.txt)")
        return

    distributions = list(plot_data)
    fig, axes = plt.subplots(2, 3, figsize=(16, 9))
    axes = axes.ravel()
    all_algorithms = list(dict.fromkeys(
        algo for dist in plot_data.values() for algo in dist
    ))
    colors = ["tab:blue", "tab:orange", "tab:green", "tab:red", "tab:purple", "tab:brown"]
    markers = ["o", "s", "^", "v", "D", "x"]

    for ax, dist_name in zip(axes, distributions):
        for idx, algo_name in enumerate(all_algorithms):
            points = plot_data[dist_name].get(algo_name)
            if not points:
                continue
            ns = [n for n, _ in points]
            ts = [t for _, t in points]
            slope = log_log_slope(points)
            ax.plot(ns, ts, marker=markers[idx % len(markers)],
                    color=colors[idx % len(colors)], linewidth=1.5,
                    label=f"{algo_name} (наклон≈{slope:.2f})")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("размер входа n")
        ax.set_ylabel("время, с")
        ax.set_title(f"Распределение: {dist_name}")
        ax.grid(True, which="both", linewidth=0.3)
        ax.legend(fontsize=7, loc="upper left")

    # Шестая ячейка пуста — скрываем её
    for ax in axes[len(distributions):]:
        ax.set_visible(False)

    fig.suptitle("ЛР 4. Время сортировок в осях log-log", fontsize=14)
    fig.tight_layout()
    out_path = Path.cwd() / "lab04_sorts.png"
    fig.savefig(out_path, dpi=150)
    print(f"\nГрафик сохранён: {out_path}")


def run_benchmarks(seed: int) -> None:
    rng = random.Random(seed)
    algorithms = [
        ("merge_sort", merge_sort),
        ("counting_sort", lambda a: counting_sort(a, key_max=max(a, default=0))),
        ("radix_sort_lsd", radix_sort_lsd),
        ("heap_sort", heap_sort),
        ("quick_sort (ЛР 3)", lambda a: quick_sort(a, random.Random(seed))),
        ("sorted() (эталон)", sorted),
    ]
    plot_data: dict[str, dict[str, list[tuple[int, float]]]] = {}
    for n in SIZES:
        datasets = make_datasets(rng, n)
        print(f"\nn = {n}:")
        for dist_name, data in datasets.items():
            plot_data.setdefault(dist_name, {})
            print(f"  распределение {dist_name}:")
            for algo_name, fn in algorithms:
                if algo_name == "counting_sort" and dist_name == "random_wide":
                    # счётчики размера ~10^9 не помещаются в память — граница
                    # применимости counting; зафиксировать в таблице свойств
                    print(f"    {algo_name:>18}: пропуск (диапазон ключей)")
                    continue
                t = bench(fn, data)
                plot_data[dist_name].setdefault(algo_name, []).append((n, t))
                print(f"    {algo_name:>18}: t = {t:.9g} c")
    plot_results(plot_data)
    # Таблица свойств (заполняется по замерам и теории) включается в отчёт:
    #   merge_sort      — O(n log n) во всех случаях, память O(n), стабильна;
    #   counting_sort   — O(n + k), память O(n + k), стабильна, k = key_max + 1;
    #   radix_sort_lsd  — O(d * (n + 10)), память O(n + 10), стабильна;
    #   heap_sort       — O(n log n) во всех случаях, память O(1), нестабильна;
    #   quick_sort      — O(n log n) в среднем, O(n^2) в худшем, стек O(log n), копия O(n);
    #   sorted()        — Timsort: O(n log n), O(n) в лучшем случае, память O(n).


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    args = ap.parse_args()
    seed = 30 + args.variant
    random.seed(seed)
    print(f"Вариант {args.variant}, seed={seed}")
    self_check()
    run_benchmarks(seed)


if __name__ == "__main__":
    main()
