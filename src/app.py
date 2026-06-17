from __future__ import annotations

import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .config import AppConfig, config_path, load_config, save_config
from .copywriter import generate_copy
from .hotlists import HotItem, fetch_hotlist
from .image_analysis import inspect_image
from .llm_client import LLMError, vision_description


class MediaCopyAssistant(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("自媒体文案助手")
        self.geometry("1100x760")
        self.minsize(960, 660)
        self.config_data = load_config()
        self.image_path = tk.StringVar()
        self.platform = tk.StringVar(value="xiaohongshu")
        self.status = tk.StringVar(value=f"配置文件：{config_path()}")
        self.hot_items: dict[str, list[HotItem]] = {"douyin": [], "xiaohongshu": []}
        self.selected_hot_items: list[HotItem] = []
        self._build_ui()

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=12)
        root.pack(fill=tk.BOTH, expand=True)

        top = ttk.Frame(root)
        top.pack(fill=tk.X)
        ttk.Label(top, text="平台").pack(side=tk.LEFT)
        ttk.Radiobutton(top, text="小红书", variable=self.platform, value="xiaohongshu").pack(side=tk.LEFT, padx=8)
        ttk.Radiobutton(top, text="抖音", variable=self.platform, value="douyin").pack(side=tk.LEFT)
        ttk.Button(top, text="刷新热点", command=self.refresh_hotlists).pack(side=tk.LEFT, padx=12)
        ttk.Button(top, text="选择图片", command=self.choose_image).pack(side=tk.LEFT)
        ttk.Entry(top, textvariable=self.image_path).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)

        panes = ttk.PanedWindow(root, orient=tk.HORIZONTAL)
        panes.pack(fill=tk.BOTH, expand=True, pady=10)

        left = ttk.Frame(panes, padding=(0, 0, 8, 0))
        right = ttk.Frame(panes)
        panes.add(left, weight=1)
        panes.add(right, weight=2)

        self.hot_tree = ttk.Treeview(left, columns=("rank", "title", "heat", "source"), show="headings", height=16)
        for col, text, width in (("rank", "排名", 50), ("title", "热点", 260), ("heat", "热度", 90), ("source", "来源", 70)):
            self.hot_tree.heading(col, text=text)
            self.hot_tree.column(col, width=width, anchor=tk.W)
        self.hot_tree.pack(fill=tk.BOTH, expand=True)

        ttk.Label(left, text="补充说明").pack(anchor=tk.W, pady=(12, 4))
        self.brief_text = tk.Text(left, height=8, wrap=tk.WORD)
        self.brief_text.pack(fill=tk.X)
        ttk.Button(left, text="生成可直接发布的成品文案", command=self.generate).pack(fill=tk.X, pady=10)

        notebook = ttk.Notebook(right)
        notebook.pack(fill=tk.BOTH, expand=True)

        output_tab = ttk.Frame(notebook)
        config_tab = ttk.Frame(notebook, padding=8)
        notebook.add(output_tab, text="生成结果")
        notebook.add(config_tab, text="可选配置")

        output_tools = ttk.Frame(output_tab)
        output_tools.pack(fill=tk.X, pady=(0, 6))
        ttk.Button(output_tools, text="复制成品文案", command=self.copy_result).pack(side=tk.RIGHT)

        self.output = tk.Text(output_tab, wrap=tk.WORD, font=("Microsoft YaHei UI", 10))
        self.output.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            config_tab,
            text="这些都不是必填项。不填也可以用：程序会用内置热点选题和本地图片分析生成草稿。",
            foreground="#555555",
        ).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 12))

        self.entries: dict[str, tk.StringVar] = {}
        fields = [
            ("llm_base_url", "大模型 Base URL（可选）"),
            ("llm_api_key", "API Key（可选，不填也能生成模板草稿）"),
            ("llm_model", "模型名（可选）"),
        ]
        row = 1
        row = self._add_config_group(config_tab, row, "大模型配置", fields)
        ttk.Label(
            config_tab,
            text="热点榜单默认自动获取；接口不可用时会自动切换到内置选题，不需要你准备 TikHub 或其他接口。",
            foreground="#555555",
        ).grid(row=row + 1, column=0, columnspan=2, sticky=tk.W, pady=(8, 4))
        config_tab.columnconfigure(1, weight=1)
        ttk.Button(config_tab, text="保存可选配置", command=self.save_settings).grid(row=row + 2, column=1, sticky=tk.E, pady=8)

        ttk.Label(root, textvariable=self.status).pack(fill=tk.X)

    def _add_config_group(
        self,
        parent: ttk.Frame,
        start_row: int,
        title: str,
        fields: list[tuple[str, str]],
    ) -> int:
        ttk.Label(parent, text=title, font=("Microsoft YaHei UI", 10, "bold")).grid(
            row=start_row,
            column=0,
            columnspan=2,
            sticky=tk.W,
            pady=(4, 4),
        )
        row = start_row + 1
        for name, label in fields:
            ttk.Label(parent, text=label).grid(row=row, column=0, sticky=tk.W, pady=5)
            value = tk.StringVar(value=str(getattr(self.config_data, name)))
            self.entries[name] = value
            show = "*" if name.endswith("api_key") else ""
            ttk.Entry(parent, textvariable=value, show=show).grid(row=row, column=1, sticky=tk.EW, pady=5, padx=8)
            row += 1
        return row

    def choose_image(self) -> None:
        path = filedialog.askopenfilename(
            title="选择图片",
            filetypes=[("图片文件", "*.png;*.jpg;*.jpeg;*.webp;*.bmp"), ("所有文件", "*.*")],
        )
        if path:
            self.image_path.set(path)

    def save_settings(self) -> None:
        for name, value in self.entries.items():
            setattr(self.config_data, name, value.get().strip())
        save_config(self.config_data)
        self.status.set(f"配置已保存：{config_path()}")

    def refresh_hotlists(self) -> None:
        self.save_settings()
        self._run_background(self._refresh_worker)

    def _refresh_worker(self) -> None:
        platform = self.platform.get()
        self._set_status("正在获取热点榜单...")
        try:
            items = fetch_hotlist(platform, self.config_data)
            self.hot_items[platform] = items
            self.after(0, lambda: self._render_hot_items(items))
            source = items[0].source if items else "热点"
            self._set_status(f"已准备 {len(items)} 条选题，来源：{source}")
        except Exception as exc:  # noqa: BLE001
            self._set_status(str(exc))
            self.after(0, lambda: messagebox.showwarning("热点获取失败", str(exc)))

    def _render_hot_items(self, items: list[HotItem]) -> None:
        self.hot_tree.delete(*self.hot_tree.get_children())
        for item in items:
            self.hot_tree.insert("", tk.END, values=(item.rank, item.title, item.heat, item.source))

    def generate(self) -> None:
        if not self.image_path.get().strip():
            messagebox.showinfo("需要图片", "请先选择一张图片")
            return
        self.selected_hot_items = self._selected_hot_items()
        self.save_settings()
        self._run_background(self._generate_worker)

    def _generate_worker(self) -> None:
        platform = self.platform.get()
        self._set_status("正在识别图片并生成文案...")
        try:
            insight = inspect_image(self.image_path.get())
            try:
                vision_text = vision_description(self.config_data, self.image_path.get())
            except LLMError as exc:
                vision_text = f"视觉模型未启用：{exc}"
            items = self.selected_hot_items or self.hot_items.get(platform) or []
            if not items:
                try:
                    items = fetch_hotlist(platform, self.config_data, limit=10)
                except Exception:
                    items = []
            brief = self.brief_text.get("1.0", tk.END).strip()
            result = generate_copy(self.config_data, platform, insight, vision_text, items, brief)
            self.after(0, lambda: self._set_output(result))
            self._set_status("成品文案生成完成，可以直接复制使用")
        except Exception as exc:  # noqa: BLE001
            self._set_status(str(exc))
            self.after(0, lambda: messagebox.showerror("生成失败", str(exc)))

    def _set_output(self, text: str) -> None:
        self.output.delete("1.0", tk.END)
        self.output.insert(tk.END, text)

    def _selected_hot_items(self) -> list[HotItem]:
        items: list[HotItem] = []
        for iid in self.hot_tree.selection():
            rank, title, heat, source = self.hot_tree.item(iid, "values")
            items.append(HotItem(rank=int(rank), title=str(title), heat=str(heat), source=str(source)))
        return items

    def copy_result(self) -> None:
        text = self.output.get("1.0", tk.END).strip()
        if not text:
            messagebox.showinfo("没有内容", "请先生成文案")
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self.status.set("成品文案已复制，可以直接粘贴使用")

    def _set_status(self, text: str) -> None:
        self.after(0, lambda: self.status.set(text))

    def _run_background(self, target) -> None:
        threading.Thread(target=target, daemon=True).start()


def main() -> None:
    app = MediaCopyAssistant()
    app.mainloop()
