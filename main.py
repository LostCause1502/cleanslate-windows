from __future__ import annotations

import os
import threading
import customtkinter as ctk
from tkinter import messagebox

from cleanslate.scanner import scan_locations, format_bytes, _default_roots
from cleanslate.cleaner import clean_candidates
from cleanslate.history import record_cleanup

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class CleanSlateApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("CLEANSLATE — Windows Cleanup")
        self.geometry("1120x760")
        self.minsize(900, 620)
        self.configure(fg_color="#0c111b")
        self.candidates = []
        self.vars = []
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._header()
        self._summary()
        self._content()
        self._footer()
        self._status("Ready. Scan is read-only; nothing is removed automatically.")

    def _header(self):
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=28, pady=(24, 10))
        ctk.CTkLabel(top, text="CLEANSLATE", font=ctk.CTkFont(size=27, weight="bold"),
                     text_color="#f1f5f9").pack(side="left")
        ctk.CTkLabel(top, text="WINDOWS STORAGE CARE  /  v0.1.0",
                     font=ctk.CTkFont(size=11, weight="bold"), text_color="#8b9bb4").pack(side="right", pady=8)

    def _summary(self):
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=1, column=0, sticky="ew", padx=28, pady=10)
        row.grid_columnconfigure((0, 1, 2), weight=1)
        self.space_label = self._metric(row, 0, "DISCOVERED SPACE", "—", "#68d391")
        self.files_label = self._metric(row, 1, "CANDIDATE FILES", "—", "#e2e8f0")
        self.state_label = self._metric(row, 2, "SCAN STATUS", "Not scanned", "#e2e8f0")

    def _metric(self, parent, column, title, value, color):
        card = ctk.CTkFrame(parent, fg_color="#151e2d", corner_radius=14)
        card.grid(row=0, column=column, sticky="ew", padx=7, pady=4)
        ctk.CTkLabel(card, text=title, text_color="#8b9bb4",
                     font=ctk.CTkFont(size=10, weight="bold")).pack(anchor="w", padx=17, pady=(14, 3))
        label = ctk.CTkLabel(card, text=value, text_color=color,
                             font=ctk.CTkFont(size=23, weight="bold"))
        label.pack(anchor="w", padx=17, pady=(0, 15))
        return label

    def _content(self):
        self.panel = ctk.CTkFrame(self, fg_color="#151e2d", corner_radius=16)
        self.panel.grid(row=2, column=0, sticky="nsew", padx=28, pady=12)
        self.panel.grid_columnconfigure(0, weight=1)
        self.panel.grid_rowconfigure(2, weight=1)
        head = ctk.CTkFrame(self.panel, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 5))
        ctk.CTkLabel(head, text="Cleanup candidates", font=ctk.CTkFont(size=17, weight="bold"),
                     text_color="#f1f5f9").pack(side="left")
        self.select_button = ctk.CTkButton(head, text="Select all", width=100, height=30,
                                           command=self._select_all, state="disabled")
        self.select_button.pack(side="right")
        self.note = ctk.CTkLabel(self.panel, text="Run a scan to inspect supported locations.",
                                 text_color="#8b9bb4", anchor="w")
        self.note.grid(row=1, column=0, sticky="ew", padx=20, pady=(3, 10))
        self.list_frame = ctk.CTkScrollableFrame(self.panel, fg_color="#101826", corner_radius=10)
        self.list_frame.grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 15))
        self.list_frame.grid_columnconfigure(0, weight=1)

    def _footer(self):
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew", padx=28, pady=(5, 20))
        self.status = ctk.CTkLabel(footer, text="", text_color="#91a0b8", anchor="w")
        self.status.pack(fill="x", pady=(0, 12))
        buttons = ctk.CTkFrame(footer, fg_color="transparent")
        buttons.pack(fill="x")
        self.scan_button = ctk.CTkButton(buttons, text="Scan system", height=42, width=155,
                                         command=self._start_scan)
        self.scan_button.pack(side="left")
        self.dry_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(buttons, text="Dry run (preview only)", variable=self.dry_var,
                        text_color="#cbd5e1").pack(side="left", padx=18)
        self.clean_button = ctk.CTkButton(buttons, text="Clean selected", height=42, width=155,
                                          fg_color="#16865b", hover_color="#116b49",
                                          command=self._start_clean, state="disabled")
        self.clean_button.pack(side="right")

    def _status(self, message):
        self.status.configure(text=message)

    def _start_scan(self):
        self.scan_button.configure(state="disabled", text="Scanning…")
        self._status("Scanning approved locations. This operation is read-only.")
        threading.Thread(target=self._scan_worker, daemon=True).start()

    def _scan_worker(self):
        result = scan_locations()
        self.after(0, lambda: self._show_scan(result))

    def _show_scan(self, result):
        self.candidates = list(result.candidates)
        self.vars = []
        for widget in self.list_frame.winfo_children():
            widget.destroy()
        if not self.candidates:
            ctk.CTkLabel(self.list_frame, text="No candidates found in supported locations.",
                         text_color="#aab7c9").pack(pady=35)
        else:
            for item in self.candidates:
                var = ctk.BooleanVar(value=False)
                self.vars.append(var)
                line = ctk.CTkFrame(self.list_frame, fg_color="#172235", corner_radius=8)
                line.pack(fill="x", padx=7, pady=4)
                ctk.CTkCheckBox(line, text="", variable=var, width=25).pack(side="left", padx=(10, 2), pady=10)
                labels = ctk.CTkFrame(line, fg_color="transparent")
                labels.pack(side="left", fill="x", expand=True, padx=5, pady=6)
                ctk.CTkLabel(labels, text=item.path.name, text_color="#e5edf7", anchor="w",
                             font=ctk.CTkFont(size=12, weight="bold")).pack(fill="x")
                ctk.CTkLabel(labels, text=str(item.path), text_color="#8091a9", anchor="w",
                             font=ctk.CTkFont(size=10)).pack(fill="x")
                ctk.CTkLabel(line, text=f"{item.category}  ·  {format_bytes(item.size)}",
                             text_color="#a8b8cc", font=ctk.CTkFont(size=10)).pack(side="right", padx=12)
        self.space_label.configure(text=format_bytes(result.total_bytes))
        self.files_label.configure(text=str(result.total_files))
        self.state_label.configure(text="Complete")
        self.note.configure(text=f"{len(result.scanned_roots)} locations inspected · {result.inaccessible} inaccessible/changed items skipped.")
        self.scan_button.configure(state="normal", text="Scan again")
        self.clean_button.configure(state="normal" if self.candidates else "disabled")
        self.select_button.configure(state="normal" if self.candidates else "disabled")
        self._status("Scan complete. Nothing has been deleted.")

    def _select_all(self):
        select = not all(var.get() for var in self.vars)
        for var in self.vars:
            var.set(select)
        self.select_button.configure(text="Deselect all" if select else "Select all")

    def _start_clean(self):
        selected = [item for item, var in zip(self.candidates, self.vars) if var.get()]
        if not selected:
            messagebox.showinfo("CLEANSLATE", "Select at least one file first.")
            return
        dry = self.dry_var.get()
        title = "Preview" if dry else "PERMANENT DELETION"
        paths = "\n".join(str(item.path) for item in selected[:8])
        if len(selected) > 8:
            paths += f"\n…and {len(selected)-8} more."
        if not messagebox.askyesno(title,
            f"{len(selected)} files · {format_bytes(sum(x.size for x in selected))}\n\n{paths}\n\nContinue?",
            icon="warning"):
            return
        roots = {category: path for category, path in _default_roots()}
        self.clean_button.configure(state="disabled")
        self._status("Processing selected files…")
        threading.Thread(target=self._clean_worker, args=(selected, roots, dry), daemon=True).start()

    def _clean_worker(self, selected, roots, dry):
        result = clean_candidates(selected, roots, dry_run=dry)
        record_cleanup(result.deleted, result.reclaimed_bytes, result.skipped, dry)
        self.after(0, lambda: self._show_cleanup(result, dry))

    def _show_cleanup(self, result, dry):
        self.clean_button.configure(state="normal")
        if dry:
            self._status(f"Preview complete · {result.skipped} skipped · no files deleted.")
            messagebox.showinfo("Dry run", "Preview only. No files were deleted.")
        else:
            self._status(f"Cleanup complete · {result.deleted} removed · {format_bytes(result.reclaimed_bytes)} reclaimed · {result.skipped} skipped.")
            messagebox.showinfo("Cleanup complete",
                f"Removed: {result.deleted}\nReclaimed: {format_bytes(result.reclaimed_bytes)}\nSkipped: {result.skipped}")
            self._start_scan()


if __name__ == "__main__":
    if os.name != "nt":
        print("CLEANSLATE is designed for Windows 10/11.")
    CleanSlateApp().mainloop()
