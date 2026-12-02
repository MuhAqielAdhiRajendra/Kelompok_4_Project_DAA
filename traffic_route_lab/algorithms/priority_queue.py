"""Min-heap biner yang ditulis manual (dipakai Greedy dan Dijkstra)."""


class MinHeap:
    def __init__(self):
        self._data = []
        self._counter = 0  # pemecah seri: prioritas sama -> yang masuk duluan keluar duluan

    def __len__(self):
        return len(self._data)

    def peek_priority(self):
        return self._data[0][0] if self._data else float("inf")

    def push(self, priority, item):
        self._data.append((priority, self._counter, item))
        self._counter += 1
        self._sift_up(len(self._data) - 1)

    def pop(self):
        """Ambil (prioritas, item) terkecil."""
        data = self._data
        last = data.pop()
        if not data:
            return last[0], last[2]
        top = data[0]
        data[0] = last
        self._sift_down(0)
        return top[0], top[2]

    def _sift_up(self, i):
        data = self._data
        while i > 0:
            parent = (i - 1) // 2
            if data[i][:2] >= data[parent][:2]:
                break
            data[i], data[parent] = data[parent], data[i]
            i = parent

    def _sift_down(self, i):
        data = self._data
        n = len(data)
        while True:
            smallest, left, right = i, 2 * i + 1, 2 * i + 2
            if left < n and data[left][:2] < data[smallest][:2]:
                smallest = left
            if right < n and data[right][:2] < data[smallest][:2]:
                smallest = right
            if smallest == i:
                return
            data[i], data[smallest] = data[smallest], data[i]
            i = smallest
