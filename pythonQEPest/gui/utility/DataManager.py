from pythonQEPest.gui.utility.DataManagerMeta import DataManagerMeta


class DataManager(metaclass=DataManagerMeta):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._file_data: list[tuple] = []
        self._result_data: list[tuple] = []
        self._file_seen: set[tuple] = set()
        self._result_seen: set[tuple] = set()
        self._next_file_id: int = 0
        self._undo_stack: list[tuple[list[tuple], list[tuple]]] = []

    def _recompute_file_index(self) -> None:
        self._file_seen = {tuple(row) for row in self._file_data}
        self._next_file_id = (
            max((int(row[0]) for row in self._file_data), default=-1) + 1
        )

    def _recompute_result_index(self) -> None:
        self._result_seen = {tuple(row) for row in self._result_data}

    def push_undo(self):
        self._undo_stack.append(
            (
                list(self._file_data),
                list(self._result_data),
            )
        )
        if len(self._undo_stack) > 50:
            self._undo_stack.pop(0)

    def undo(self):
        if not self._undo_stack:
            return None
        self._file_data, self._result_data = self._undo_stack.pop()
        self._recompute_file_index()
        self._recompute_result_index()
        return True

    @property
    def file_data(self):
        return self._file_data

    @property
    def result_data(self):
        return self._result_data

    @property
    def next_file_id(self) -> int:
        return self._next_file_id

    def clear(self, lst):
        lst.clear()
        if lst is self._file_data:
            self._file_seen.clear()
            self._next_file_id = 0
        elif lst is self._result_data:
            self._result_seen.clear()
        return self

    def add(self, lst, entry):
        entry_tuple = tuple(entry) if isinstance(entry, list) else entry
        if lst is self._file_data:
            if entry_tuple not in self._file_seen:
                self._file_data.append(entry_tuple)
                self._file_seen.add(entry_tuple)
                entry_id = int(entry_tuple[0])
                if entry_id >= self._next_file_id:
                    self._next_file_id = entry_id + 1
        elif lst is self._result_data:
            if entry_tuple not in self._result_seen:
                self._result_data.append(entry_tuple)
                self._result_seen.add(entry_tuple)
        elif entry not in lst:
            lst.append(entry)
        return self

    def update(self, lst, index, new_entry):
        if 0 <= index < len(lst):
            normalized = tuple(new_entry) if isinstance(new_entry, list) else new_entry
            lst[index] = normalized
            if lst is self._file_data:
                self._recompute_file_index()
            elif lst is self._result_data:
                self._recompute_result_index()
        return self

    def remove_by_id(self, lst, id: str | int):
        return [row for row in lst if row[0] != id]

    def remove_by_ids(self, lst, ids: list[str | int] | set[str | int]):
        ids_set = set(ids)
        return [row for row in lst if row[0] not in ids_set]

    def clear_file(self):
        return self.clear(self.file_data)

    def add_file(self, entry):
        return self.add(self.file_data, entry)

    def update_file(self, index, new_entry):
        return self.update(self.file_data, index, new_entry)

    def remove_file_by_id(self, id: str | int):
        self._file_data = self.remove_by_id(self.file_data, id)
        self._recompute_file_index()
        return self

    def remove_file_by_ids(self, ids: list[str | int] | set[str | int]):
        self._file_data = self.remove_by_ids(self.file_data, ids)
        self._recompute_file_index()
        return self

    def clear_result(self):
        return self.clear(self.result_data)

    def add_result(self, entry):
        return self.add(self.result_data, entry)

    def update_result(self, index, new_entry):
        return self.update(self.result_data, index, new_entry)

    def remove_result_by_id(self, id: str | int):
        self._result_data = self.remove_by_id(self.result_data, id)
        self._recompute_result_index()
        return self

    def remove_result_by_ids(self, ids: list[str | int] | set[str | int]):
        self._result_data = self.remove_by_ids(self.result_data, ids)
        self._recompute_result_index()
        return self
