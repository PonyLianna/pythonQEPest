from tkinter import filedialog, messagebox

from pythonQEPest.dto.QEPestInput import QEPestInput
from pythonQEPest.gui.actions.actions_crud import _split_row
from pythonQEPest.gui.utility.DataManager import DataManager


class GUIActionsOther:
    def __init__(self, root, data_tree, result_tree, save_button, qepest, entry_panel):
        self.data_manager = DataManager()
        self.root = root
        self.data_tree = data_tree
        self.result_tree = result_tree
        self.save_button = save_button
        self.qepest = qepest
        self.entry_panel = entry_panel

    def load_file(self, *args):
        file_path = filedialog.askopenfilename(
            filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv")]
        )
        if not file_path:
            return

        try:
            with open(file_path, encoding="utf-8") as file:
                self.data_manager.push_undo()
                self.data_manager.clear_file()
                self.data_manager.clear_result()
                self.data_tree.delete(*self.data_tree.get_children())
                self.result_tree.delete(*self.result_tree.get_children())
                self.save_button.config(state="disabled")

                for line in file:
                    parts = _split_row(line)
                    if len(parts) == 7:
                        try:
                            float(parts[1])
                        except ValueError:
                            continue
                        idx = self.data_manager.next_file_id
                        self.data_manager.add_file((idx, *parts))
                        self.data_tree.insert("", "end", values=(idx, *parts))

            self.entry_panel.reset_after_save(self.data_manager.next_file_id)
            messagebox.showinfo(
                "File uploaded", f"Loaded {len(self.data_manager.file_data)} rows."
            )
        except Exception as e:
            messagebox.showerror("Loading error", str(e))

    def add_entry(self):
        next_id = self.data_manager.next_file_id
        self.entry_panel.clear_for_add(next_id)

    def _find_result_tree_item(self, item_id, row_id: int):
        for child in self.result_tree.get_children(""):
            try:
                if int(self.result_tree.set(child, "ID")) == row_id:
                    return child
            except (TypeError, ValueError):
                continue
        if self.result_tree.exists(item_id):
            return item_id
        return None

    def save_from_panel(self, mode, item_id, values):
        normalized_values = (int(values[0]), *values[1:])
        self.data_manager.push_undo()
        if mode == "add":
            self.data_manager.add_file(normalized_values)
            self.data_tree.insert(
                "", "end", values=tuple(str(v) for v in normalized_values)
            )
            next_id = self.data_manager.next_file_id
            self.entry_panel.reset_after_save(next_id)
            messagebox.showinfo(
                "Added",
                "The entry has been added. Process the data to update the result.",
            )
        elif mode == "edit" and item_id:
            try:
                old_id = int(self.data_tree.set(item_id, self.data_tree["columns"][0]))
            except (TypeError, ValueError):
                old_id = normalized_values[0]

            str_values = tuple(str(v) for v in normalized_values)
            self.data_tree.item(item_id, values=str_values)

            result_item_id = self._find_result_tree_item(item_id, old_id)
            if result_item_id is not None:
                child_values = list(self.result_tree.item(result_item_id, "values"))
                if len(child_values) >= 2:
                    child_values[0] = str(normalized_values[0])
                    child_values[1] = str(normalized_values[1])
                    self.result_tree.item(result_item_id, values=tuple(child_values))

                for ridx, row in enumerate(self.data_manager.result_data):
                    if int(row[0]) == old_id:
                        updated = list(row)
                        updated[0] = normalized_values[0]
                        updated[1] = str(normalized_values[1])
                        self.data_manager.update_result(
                            index=ridx, new_entry=tuple(updated)
                        )
                        break

            for idx, row in enumerate(self.data_manager.file_data):
                if int(row[0]) == old_id:
                    self.data_manager.update_file(
                        index=idx, new_entry=normalized_values
                    )
                    break

            messagebox.showinfo("Saved", "The entry has been updated.")

    def process_data(self):
        if not self.data_manager.file_data:
            messagebox.showwarning("No data", "Please add or upload data first.")
            return

        self.data_manager.push_undo()
        self.data_manager.clear_result()
        self.result_tree.delete(*self.result_tree.get_children())

        for row in self.data_manager.file_data:
            try:
                result_row = (
                    row[0],
                    *self.qepest.compute_params(
                        QEPestInput.from_array(row[1:])
                    ).to_array(),
                )
            except ValueError as e:
                messagebox.showwarning("Warning!", f"Line number: {row[0]}\n{str(e)}")
                continue
            self.data_manager.add_result(result_row)
            self.result_tree.insert("", "end", values=result_row)

        self.save_button.config(
            state="normal" if self.data_manager.result_data else "disabled"
        )

    def save_result(self, *args):
        if not self.data_manager.result_data:
            messagebox.showwarning("No result", "Process the data first.")
            return

        save_path = filedialog.asksaveasfilename(
            defaultextension=".txt", filetypes=[("Text files", "*.txt")]
        )
        if not save_path:
            return

        try:
            with open(save_path, "w", encoding="utf-8") as file:
                file.write("Name\tQEH\tQEI\tQEF\n")
                for row in self.data_manager.result_data:
                    export_values = row[1:] if len(row) == 5 else row
                    file.write("\t".join(map(str, export_values)) + "\n")

            messagebox.showinfo("Saved", f"The result is saved in: {save_path}")

        except Exception as e:
            messagebox.showerror("Saving error", str(e))
