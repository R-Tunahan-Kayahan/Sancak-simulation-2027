"""Dinamik slot ataması: hangi İHA hangi formasyon slotuna gitsin?

Formasyon değişince her İHA'nın sabit bir slota (drone1 -> slot 0, drone2 -> slot 1 ...) gitmesi
yerine, o andaki gerçek konumlara bakılır ve TOPLAM yol en kısa olacak şekilde eşleştirme yapılır
(atama problemi, Macar / Kuhn-Munkres algoritması, O(n^3)).

Toplam Öklid mesafesini en aza indiren eşleştirmede iki İHA'nın düz yolları birbirini KESMEZ;
yani "en yakın İHA en yakın noktaya geçer" mantığı aynı zamanda çarpışma riskini de azaltır.
Herhangi bir İHA sayısı için çalışır, harici kütüphane gerektirmez.
"""
import math

_EPS_KEEP = 1e-3      # eşit maliyette önceki slotu koru (gereksiz yer değiştirmeyi önler)


def hungarian(cost):
    """Kare maliyet matrisi için en düşük toplam maliyetli atama. [satır] -> sütun listesi döner."""
    n = len(cost)
    if n == 0:
        return []
    INF = float("inf")
    u = [0.0] * (n + 1)
    v = [0.0] * (n + 1)
    p = [0] * (n + 1)            # p[j]: j. sütuna atanmış satır (1 tabanlı)
    way = [0] * (n + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [INF] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], INF, 0
            for j in range(1, n + 1):
                if used[j]:
                    continue
                cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                if cur < minv[j]:
                    minv[j], way[j] = cur, j0
                if minv[j] < delta:
                    delta, j1 = minv[j], j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
    res = [0] * n
    for j in range(1, n + 1):
        res[p[j] - 1] = j - 1
    return res


def assign_slots(positions, slots, prev=None):
    """positions[i]: i. İHA'nın (x, y) konumu, slots[j]: j. slotun (x, y) konumu (aynı çerçevede).

    prev: önceki atama (prev[i] = slot indeksi). Eşit maliyetli seçeneklerde önceki korunur.
    Döndürür: res[i] = i. İHA'nın gideceği slot indeksi.
    """
    n = len(positions)
    if n != len(slots):
        raise ValueError("İHA sayısı ile slot sayısı eşit olmalı")
    cost = [[math.dist(p, s) for s in slots] for p in positions]
    if prev is not None and len(prev) == n:
        for i, j in enumerate(prev):
            if 0 <= j < n:
                cost[i][j] -= _EPS_KEEP
    return hungarian(cost)


def total_distance(positions, slots, res):
    return sum(math.dist(positions[i], slots[j]) for i, j in enumerate(res))
