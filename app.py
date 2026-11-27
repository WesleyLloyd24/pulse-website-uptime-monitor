
from __future__ import annotations

import csv
import queue
import threading
from datetime import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk

from .checker import check_website, normalize_url
from .storage import load_data, save_data


BG = "#0B1120"
SIDEBAR = "#101A2D"
PANEL = "#131F33"
PANEL_ALT = "#18263D"
BORDER = "#263650"
TEXT = "#F2F6FC"
MUTED = "#91A1B8"
ACCENT = "#36C5A1"
BLUE = "#5B9BFF"
RED = "#F16D78"
AMBER = "#F2B766"


class UptimeMonitorApp:

    def __init__(self, root: ctk.CTk):
        self.root = root
        self.root.title("Pulse | Website Uptime Monitor")
        self.root.geometry("1280x820")
        self.root.minsize(1050, 700)
        self.root.configure(fg_color=BG)

        self.data = load_data()
        self.websites = list(self.data.get("websites", []))
        self.history = list(self.data.get("history", []))

        self.result_queue = queue.Queue()
        self.busy = False
        self.auto_enabled = False
        self.auto_job = None

        self.selected_url = None
        self.current_page = "Overview"

        self.search_var = ctk.StringVar(value="")
        self.history_search_var = ctk.StringVar(value="")
        self.history_filter_var = ctk.StringVar(value="All")

        self._build_layout()
        self._refresh_all()
        self.root.after(150, self._process_queue)

    # --------------------------------------------------
    # MAIN LAYOUT
    # --------------------------------------------------

    def _build_layout(self):

        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(
            self.root,
            width=230,
            corner_radius=0,
            fg_color=SIDEBAR
        )

        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        brand = ctk.CTkFrame(
            self.sidebar,
            fg_color="transparent"
        )

        brand.pack(fill="x", padx=22, pady=(26, 34))

        ctk.CTkLabel(
            brand,
            text="◉  PULSE",
            text_color=ACCENT,
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w")

        ctk.CTkLabel(
            brand,
            text="WEBSITE MONITORING",
            text_color=MUTED,
            font=ctk.CTkFont(size=9, weight="bold")
        ).pack(anchor="w", pady=(5, 0))

        ctk.CTkLabel(
            self.sidebar,
            text="WORKSPACE",
            text_color="#63748E",
            font=ctk.CTkFont(size=10, weight="bold")
        ).pack(anchor="w", padx=23, pady=(0, 10))

        self.nav_buttons = {}

        self.nav_buttons["Overview"] = self._nav_item(
            "▦", "Overview"
        )

        self.nav_buttons["Websites"] = self._nav_item(
            "◎", "Websites"
        )

        self.nav_buttons["Check history"] = self._nav_item(
            "◷", "Check history"
        )

        bottom = ctk.CTkFrame(
            self.sidebar,
            fg_color="transparent"
        )

        bottom.pack(
            side="bottom",
            fill="x",
            padx=20,
            pady=22
        )

        ctk.CTkFrame(
            bottom,
            height=1,
            fg_color=BORDER
        ).pack(fill="x", pady=(0, 14))

        ctk.CTkLabel(
            bottom,
            text="LOCAL MONITORING",
            text_color=ACCENT,
            font=ctk.CTkFont(size=10, weight="bold")
        ).pack(anchor="w")

        ctk.CTkLabel(
            bottom,
            text="Your data stays on this device.",
            text_color=MUTED,
            font=ctk.CTkFont(size=10),
            wraplength=170,
            justify="left"
        ).pack(anchor="w", pady=(5, 0))

        # Main workspace

        self.main = ctk.CTkFrame(
            self.root,
            fg_color=BG,
            corner_radius=0
        )

        self.main.grid(row=0, column=1, sticky="nsew")

        self.main.grid_columnconfigure(0, weight=1)
        self.main.grid_rowconfigure(3, weight=1)

        self._build_dashboard()

        self.page_frame = None

        self._show_page("Overview")

    def _nav_item(self, symbol, label):

        button = ctk.CTkButton(
            self.sidebar,
            text=f"  {symbol}    {label}",
            anchor="w",
            height=42,
            corner_radius=8,
            fg_color="transparent",
            hover_color=PANEL_ALT,
            text_color=MUTED,
            font=ctk.CTkFont(size=12),
            command=lambda: self._show_page(label)
        )

        button.pack(fill="x", padx=13, pady=3)

        return button

    # --------------------------------------------------
    # DASHBOARD
    # --------------------------------------------------

    def _build_dashboard(self):

        self.dashboard_top = ctk.CTkFrame(
            self.main,
            fg_color="transparent"
        )

        self.dashboard_top.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=30,
            pady=(25, 16)
        )

        self.dashboard_top.grid_columnconfigure(0, weight=1)

        heading = ctk.CTkFrame(
            self.dashboard_top,
            fg_color="transparent"
        )

        heading.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            heading,
            text="Monitoring overview",
            text_color=TEXT,
            font=ctk.CTkFont(size=25, weight="bold")
        ).pack(anchor="w")

        ctk.CTkLabel(
            heading,
            text="Track availability and performance across your websites.",
            text_color=MUTED,
            font=ctk.CTkFont(size=12)
        ).pack(anchor="w", pady=(4, 0))

        actions = ctk.CTkFrame(
            self.dashboard_top,
            fg_color="transparent"
        )

        actions.grid(row=0, column=1, sticky="e")

        self.auto_button = ctk.CTkButton(
            actions,
            text="○  Auto-monitor: Off",
            width=160,
            fg_color=PANEL_ALT,
            hover_color=BORDER,
            text_color=TEXT,
            command=self._toggle_auto
        )

        self.auto_button.pack(side="left", padx=(0, 9))

        ctk.CTkButton(
            actions,
            text="+  Add website",
            width=135,
            fg_color=ACCENT,
            hover_color="#27A987",
            text_color="#071A19",
            font=ctk.CTkFont(weight="bold"),
            command=self._add_dialog
        ).pack(side="left")

        # KPI cards

        self.kpi_row = ctk.CTkFrame(
            self.main,
            fg_color="transparent"
        )

        self.kpi_row.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=30,
            pady=(0, 18)
        )

        for i in range(4):
            self.kpi_row.grid_columnconfigure(i, weight=1)

        self.kpi_cards = []

        cards = [
            ("MONITORED WEBSITES", BLUE),
            ("ONLINE", ACCENT),
            ("OFFLINE / ERROR", RED),
            ("AVG. RESPONSE", AMBER)
        ]

        for i, (label, accent) in enumerate(cards):

            card = ctk.CTkFrame(
                self.kpi_row,
                fg_color=PANEL,
                corner_radius=12,
                border_width=1,
                border_color=BORDER
            )

            card.grid(
                row=0,
                column=i,
                sticky="ew",
                padx=9
            )

            ctk.CTkLabel(
                card,
                text=label,
                text_color=MUTED,
                font=ctk.CTkFont(size=10, weight="bold")
            ).pack(anchor="w", padx=16, pady=(15, 4))

            value = ctk.CTkLabel(
                card,
                text="0",
                text_color=accent,
                font=ctk.CTkFont(size=27, weight="bold")
            )

            value.pack(anchor="w", padx=16)

            detail = ctk.CTkLabel(
                card,
                text="—",
                text_color=MUTED,
                font=ctk.CTkFont(size=10)
            )

            detail.pack(anchor="w", padx=16, pady=(1, 14))

            self.kpi_cards.append((value, detail))

        # Dashboard content

        self.dashboard_content = ctk.CTkFrame(
            self.main,
            fg_color="transparent"
        )

        self.dashboard_content.grid(
            row=2,
            column=0,
            rowspan=2,
            sticky="nsew",
            padx=30,
            pady=(0, 24)
        )

        self.dashboard_content.grid_columnconfigure(0, weight=3)
        self.dashboard_content.grid_columnconfigure(1, weight=2)
        self.dashboard_content.grid_rowconfigure(0, weight=3)
        self.dashboard_content.grid_rowconfigure(1, weight=2)

        self.sites_panel = ctk.CTkFrame(
            self.dashboard_content,
            fg_color=PANEL,
            corner_radius=12,
            border_width=1,
            border_color=BORDER
        )

        self.sites_panel.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 10),
            pady=(0, 10)
        )

        self._build_sites_panel()

        self.chart_panel = ctk.CTkFrame(
            self.dashboard_content,
            fg_color=PANEL,
            corner_radius=12,
            border_width=1,
            border_color=BORDER
        )

        self.chart_panel.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(10, 0),
            pady=(0, 10)
        )

        self._build_chart_panel()

        self.activity_panel = ctk.CTkFrame(
            self.dashboard_content,
            fg_color=PANEL,
            corner_radius=12,
            border_width=1,
            border_color=BORDER
        )

        self.activity_panel.grid(
            row=1,
            column=0,
            columnspan=2,
            sticky="nsew",
            pady=(10, 0)
        )

        self._build_activity_panel()

    def _build_sites_panel(self):

        header = ctk.CTkFrame(
            self.sites_panel,
            fg_color="transparent"
        )

        header.pack(fill="x", padx=18, pady=(16, 10))

        ctk.CTkLabel(
            header,
            text="Monitored websites",
            text_color=TEXT,
            font=ctk.CTkFont(size=15, weight="bold")
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="Run all checks  ↗",
            width=125,
            height=30,
            fg_color=PANEL_ALT,
            hover_color=BORDER,
            text_color=TEXT,
            command=self.check_all
        ).pack(side="right")

        search = ctk.CTkEntry(
            self.sites_panel,
            textvariable=self.search_var,
            placeholder_text="Search websites...",
            height=34,
            fg_color=PANEL_ALT,
            border_color=BORDER
        )

        search.pack(fill="x", padx=18, pady=(0, 10))

        self.search_var.trace_add(
            "write",
            lambda *_: self._refresh_sites()
        )

        table_header = ctk.CTkFrame(
            self.sites_panel,
            fg_color=PANEL_ALT,
            corner_radius=6
        )

        table_header.pack(fill="x", padx=18)

        for text in ["WEBSITE", "STATUS", "HTTP", "RESPONSE"]:

            ctk.CTkLabel(
                table_header,
                text=text,
                text_color=MUTED,
                font=ctk.CTkFont(size=9, weight="bold"),
                anchor="w"
            ).pack(side="left", fill="x", expand=True, padx=10, pady=9)

        self.site_rows = ctk.CTkScrollableFrame(
            self.sites_panel,
            fg_color="transparent"
        )

        self.site_rows.pack(
            fill="both",
            expand=True,
            padx=18,
            pady=(5, 6)
        )

        footer = ctk.CTkFrame(
            self.sites_panel,
            fg_color="transparent"
        )

        footer.pack(fill="x", padx=18, pady=(0, 12))

        self.selection_label = ctk.CTkLabel(
            footer,
            text="Select a website to run an individual check.",
            text_color=MUTED,
            font=ctk.CTkFont(size=10)
        )

        self.selection_label.pack(side="left")

        ctk.CTkButton(
            footer,
            text="Check selected",
            width=115,
            height=29,
            fg_color=ACCENT,
            hover_color="#27A987",
            text_color="#071A19",
            command=self.check_selected
        ).pack(side="right")

    def _build_chart_panel(self):

        header = ctk.CTkFrame(
            self.chart_panel,
            fg_color="transparent"
        )

        header.pack(fill="x", padx=18, pady=(16, 0))

        ctk.CTkLabel(
            header,
            text="Response performance",
            text_color=TEXT,
            font=ctk.CTkFont(size=15, weight="bold")
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Recent response times · milliseconds",
            text_color=MUTED,
            font=ctk.CTkFont(size=10)
        ).pack(anchor="w", pady=(3, 0))

        self.chart = ctk.CTkCanvas(
            self.chart_panel,
            bg=PANEL,
            highlightthickness=0
        )

        self.chart.pack(
            fill="both",
            expand=True,
            padx=14,
            pady=(8, 15)
        )

        self.chart.bind(
            "<Configure>",
            lambda _event: self._draw_chart()
        )

    def _build_activity_panel(self):

        header = ctk.CTkFrame(
            self.activity_panel,
            fg_color="transparent"
        )

        header.pack(fill="x", padx=18, pady=(14, 8))

        ctk.CTkLabel(
            header,
            text="Recent activity",
            text_color=TEXT,
            font=ctk.CTkFont(size=15, weight="bold")
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="Export CSV",
            width=95,
            height=28,
            fg_color=PANEL_ALT,
            hover_color=BORDER,
            text_color=TEXT,
            command=self.export_csv
        ).pack(side="right")

        self.activity_list = ctk.CTkScrollableFrame(
            self.activity_panel,
            height=115,
            fg_color="transparent"
        )

        self.activity_list.pack(
            fill="both",
            expand=True,
            padx=14,
            pady=(0, 12)
        )

    # --------------------------------------------------
    # PAGE NAVIGATION
    # --------------------------------------------------

    def _show_page(self, page):

        self.current_page = page

        # Update sidebar appearance

        for name, button in self.nav_buttons.items():

            active = name == page

            button.configure(
                fg_color=PANEL_ALT if active else "transparent",
                text_color=TEXT if active else MUTED,
                font=ctk.CTkFont(
                    size=12,
                    weight="bold" if active else "normal"
                )
            )

        # Hide dashboard components

        self.dashboard_top.grid_remove()
        self.kpi_row.grid_remove()
        self.dashboard_content.grid_remove()

        # Remove previous page

        if self.page_frame is not None:
            self.page_frame.destroy()
            self.page_frame = None

        if page == "Overview":

            self.dashboard_top.grid()
            self.kpi_row.grid()
            self.dashboard_content.grid()

            self._refresh_all()
            return

        self.page_frame = ctk.CTkFrame(
            self.main,
            fg_color="transparent"
        )

        self.page_frame.grid(
            row=0,
            column=0,
            rowspan=4,
            sticky="nsew",
            padx=30,
            pady=28
        )

        self.page_frame.grid_columnconfigure(0, weight=1)
        self.page_frame.grid_rowconfigure(1, weight=1)

        if page == "Websites":
            self._build_websites_page()

        elif page == "Check history":
            self._build_history_page()

    # --------------------------------------------------
    # WEBSITES PAGE
    # --------------------------------------------------

    def _build_websites_page(self):

        header = ctk.CTkFrame(
            self.page_frame,
            fg_color="transparent"
        )

        header.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        header.grid_columnconfigure(0, weight=1)

        title_area = ctk.CTkFrame(
            header,
            fg_color="transparent"
        )

        title_area.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            title_area,
            text="Websites",
            text_color=TEXT,
            font=ctk.CTkFont(size=26, weight="bold")
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_area,
            text="Manage and monitor all your registered websites.",
            text_color=MUTED
        ).pack(anchor="w", pady=(4, 0))

        actions = ctk.CTkFrame(
            header,
            fg_color="transparent"
        )

        actions.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            actions,
            text="Run all checks",
            fg_color=PANEL_ALT,
            hover_color=BORDER,
            text_color=TEXT,
            command=self.check_all
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            actions,
            text="+ Add website",
            fg_color=ACCENT,
            hover_color="#27A987",
            text_color="#071A19",
            command=self._add_dialog
        ).pack(side="left")

        summary = ctk.CTkFrame(
            self.page_frame,
            fg_color=PANEL,
            corner_radius=12,
            border_width=1,
            border_color=BORDER
        )

        summary.grid(row=1, column=0, sticky="nsew")
        summary.grid_columnconfigure(0, weight=1)
        summary.grid_rowconfigure(2, weight=1)

        top = ctk.CTkFrame(
            summary,
            fg_color="transparent"
        )

        top.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=20,
            pady=(18, 12)
        )

        ctk.CTkLabel(
            top,
            text=f"Registered websites ({len(self.websites)})",
            text_color=TEXT,
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(side="left")

        self.website_search = ctk.CTkEntry(
            top,
            placeholder_text="Search websites...",
            width=240,
            height=34
        )

        self.website_search.pack(side="right")

        self.website_search.bind(
            "<KeyRelease>",
            lambda _event: self._refresh_website_page()
        )

        columns = ctk.CTkFrame(
            summary,
            fg_color=PANEL_ALT,
            corner_radius=6
        )

        columns.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=20
        )

        for text in [
            "WEBSITE",
            "STATUS",
            "LAST RESPONSE",
            "HTTP",
            "ACTIONS"
        ]:

            ctk.CTkLabel(
                columns,
                text=text,
                text_color=MUTED,
                font=ctk.CTkFont(size=10, weight="bold")
            ).pack(side="left", fill="x", expand=True, padx=10, pady=12)

        self.website_page_rows = ctk.CTkScrollableFrame(
            summary,
            fg_color="transparent"
        )

        self.website_page_rows.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=20,
            pady=10
        )

        self._refresh_website_page()

    def _refresh_website_page(self):

        if not hasattr(self, "website_page_rows"):
            return

        if not self.website_page_rows.winfo_exists():
            return

        for child in self.website_page_rows.winfo_children():
            child.destroy()

        latest = self._latest_by_url()

        query = ""

        if hasattr(self, "website_search"):
            query = self.website_search.get().lower().strip()

        visible = [
            url for url in self.websites
            if query in url.lower()
        ]

        if not visible:

            ctk.CTkLabel(
                self.website_page_rows,
                text="No matching websites found.",
                text_color=MUTED
            ).pack(pady=30)

            return

        for url in visible:

            item = latest.get(url, {})

            status = item.get("status", "PENDING")

            color = (
                ACCENT if status == "UP"
                else RED if status == "DOWN"
                else AMBER
            )

            response = item.get("response_ms")

            response_text = (
                f"{response:.0f} ms"
                if isinstance(response, (int, float))
                else "—"
            )

            row = ctk.CTkFrame(
                self.website_page_rows,
                fg_color=PANEL_ALT,
                corner_radius=8
            )

            row.pack(fill="x", pady=4)

            ctk.CTkLabel(
                row,
                text=url,
                text_color=TEXT,
                anchor="w",
                font=ctk.CTkFont(size=11)
            ).pack(side="left", fill="x", expand=True, padx=10, pady=15)

            ctk.CTkLabel(
                row,
                text=f"● {status}",
                text_color=color,
                font=ctk.CTkFont(size=10, weight="bold")
            ).pack(side="left", fill="x", expand=True)

            ctk.CTkLabel(
                row,
                text=response_text,
                text_color=TEXT
            ).pack(side="left", fill="x", expand=True)

            ctk.CTkLabel(
                row,
                text=str(item.get("status_code", "—")),
                text_color=MUTED
            ).pack(side="left", fill="x", expand=True)

            buttons = ctk.CTkFrame(
                row,
                fg_color="transparent"
            )

            buttons.pack(side="left", fill="x", expand=True)

            ctk.CTkButton(
                buttons,
                text="Check",
                width=55,
                height=27,
                fg_color=ACCENT,
                hover_color="#27A987",
                text_color="#071A19",
                command=lambda value=url: self._check_one(value)
            ).pack(side="left", padx=3)

            ctk.CTkButton(
                buttons,
                text="Edit",
                width=48,
                height=27,
                fg_color=PANEL,
                hover_color=BORDER,
                command=lambda value=url: self._edit_website(value)
            ).pack(side="left", padx=3)

            ctk.CTkButton(
                buttons,
                text="Delete",
                width=55,
                height=27,
                fg_color="#6A2936",
                hover_color="#873343",
                command=lambda value=url: self._delete_website(value)
            ).pack(side="left", padx=3)

    def _check_one(self, url):

        self.selected_url = url
        self._start_checks([url])

    def _edit_website(self, old_url):

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Edit website")
        dialog.geometry("430x220")
        dialog.resizable(False, False)
        dialog.configure(fg_color=PANEL)
        dialog.transient(self.root)
        dialog.grab_set()

        ctk.CTkLabel(
            dialog,
            text="Edit monitored website",
            text_color=TEXT,
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(anchor="w", padx=24, pady=(22, 12))

        entry = ctk.CTkEntry(
            dialog,
            height=38
        )

        entry.pack(fill="x", padx=24)
        entry.insert(0, old_url)

        def save():

            try:
                new_url = normalize_url(entry.get())
            except ValueError as error:
                messagebox.showerror(
                    "Invalid website",
                    str(error),
                    parent=dialog
                )
                return

            if new_url != old_url and new_url in self.websites:

                messagebox.showinfo(
                    "Already exists",
                    "This website is already being monitored.",
                    parent=dialog
                )

                return

            index = self.websites.index(old_url)
            self.websites[index] = new_url

            # Update existing history references

            for item in self.history:
                if item.get("url") == old_url:
                    item["url"] = new_url

            if self.selected_url == old_url:
                self.selected_url = new_url

            self._save()
            dialog.destroy()
            self._refresh_all()

            if self.current_page == "Websites":
                self._refresh_website_page()

        ctk.CTkButton(
            dialog,
            text="Save changes",
            fg_color=ACCENT,
            hover_color="#27A987",
            text_color="#071A19",
            command=save
        ).pack(anchor="e", padx=24, pady=18)

    def _delete_website(self, url):

        confirm = messagebox.askyesno(
            "Delete website",
            f"Remove {url} from your monitored websites?\n\n"
            "Existing check history will be retained."
        )

        if not confirm:
            return

        self.websites.remove(url)

        if self.selected_url == url:
            self.selected_url = None

        self._save()
        self._refresh_all()

        if self.current_page == "Websites":
            self._refresh_website_page()

    # --------------------------------------------------
    # CHECK HISTORY PAGE
    # --------------------------------------------------

    def _build_history_page(self):

        header = ctk.CTkFrame(
            self.page_frame,
            fg_color="transparent"
        )

        header.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        header.grid_columnconfigure(0, weight=1)

        title_area = ctk.CTkFrame(
            header,
            fg_color="transparent"
        )

        title_area.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            title_area,
            text="Check history",
            text_color=TEXT,
            font=ctk.CTkFont(size=26, weight="bold")
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_area,
            text="Review previous website checks and performance results.",
            text_color=MUTED
        ).pack(anchor="w", pady=(4, 0))

        ctk.CTkButton(
            header,
            text="Export CSV",
            fg_color=ACCENT,
            hover_color="#27A987",
            text_color="#071A19",
            command=self.export_csv
        ).grid(row=0, column=1, sticky="e")

        panel = ctk.CTkFrame(
            self.page_frame,
            fg_color=PANEL,
            corner_radius=12,
            border_width=1,
            border_color=BORDER
        )

        panel.grid(row=1, column=0, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(2, weight=1)

        filters = ctk.CTkFrame(
            panel,
            fg_color="transparent"
        )

        filters.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=20,
            pady=18
        )

        self.history_search = ctk.CTkEntry(
            filters,
            placeholder_text="Search website...",
            width=260,
            height=36
        )

        self.history_search.pack(side="left", padx=(0, 12))

        self.history_search.bind(
            "<KeyRelease>",
            lambda _event: self._refresh_history_page()
        )

        self.history_status = ctk.CTkOptionMenu(
            filters,
            values=["All", "UP", "DOWN"],
            variable=self.history_filter_var,
            fg_color=PANEL_ALT,
            button_color=ACCENT,
            button_hover_color="#27A987",
            command=lambda _value: self._refresh_history_page()
        )

        self.history_status.pack(side="left")

        self.history_count = ctk.CTkLabel(
            filters,
            text="0 records",
            text_color=MUTED
        )

        self.history_count.pack(side="right")

        columns = ctk.CTkFrame(
            panel,
            fg_color=PANEL_ALT,
            corner_radius=6
        )

        columns.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=20
        )

        for text in [
            "DATE / TIME",
            "WEBSITE",
            "STATUS",
            "HTTP",
            "RESPONSE"
        ]:

            ctk.CTkLabel(
                columns,
                text=text,
                text_color=MUTED,
                font=ctk.CTkFont(size=10, weight="bold")
            ).pack(side="left", fill="x", expand=True, padx=10, pady=12)

        self.history_rows = ctk.CTkScrollableFrame(
            panel,
            fg_color="transparent"
        )

        self.history_rows.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=20,
            pady=10
        )

        self._refresh_history_page()

    def _refresh_history_page(self):

        if not hasattr(self, "history_rows"):
            return

        if not self.history_rows.winfo_exists():
            return

        for child in self.history_rows.winfo_children():
            child.destroy()

        query = ""

        if hasattr(self, "history_search"):
            query = self.history_search.get().lower().strip()

        selected_status = self.history_filter_var.get()

        records = [
            item for item in self.history
            if query in item.get("url", "").lower()
            and (
                selected_status == "All"
                or item.get("status") == selected_status
            )
        ]

        self.history_count.configure(
            text=f"{len(records)} records"
        )

        if not records:

            ctk.CTkLabel(
                self.history_rows,
                text="No matching monitoring records found.",
                text_color=MUTED
            ).pack(pady=35)

            return

        for item in records:

            status = item.get("status", "UNKNOWN")

            color = ACCENT if status == "UP" else RED

            response = item.get("response_ms")

            response_text = (
                f"{response:.0f} ms"
                if isinstance(response, (int, float))
                else "—"
            )

            row = ctk.CTkFrame(
                self.history_rows,
                fg_color=PANEL_ALT,
                corner_radius=7
            )

            row.pack(fill="x", pady=3)

            values = [
                item.get("checked_at", "—"),
                item.get("url", "—"),
                status,
                str(item.get("status_code", "—")),
                response_text
            ]

            for index, value in enumerate(values):

                ctk.CTkLabel(
                    row,
                    text=value,
                    text_color=color if index == 2 else TEXT,
                    anchor="w",
                    font=ctk.CTkFont(size=10)
                ).pack(
                    side="left",
                    fill="x",
                    expand=True,
                    padx=10,
                    pady=13
                )

    # --------------------------------------------------
    # DATA REFRESH
    # --------------------------------------------------

    def _latest_by_url(self):

        latest = {}

        for item in self.history:
            latest.setdefault(item["url"], item)

        return latest

    def _refresh_all(self):

        self._refresh_sites()
        self._refresh_activity()
        self._refresh_kpis()
        self._draw_chart()

        if self.current_page == "Websites":
            self._refresh_website_page()

        elif self.current_page == "Check history":
            self._refresh_history_page()

    def _refresh_sites(self):

        if not hasattr(self, "site_rows"):
            return

        for child in self.site_rows.winfo_children():
            child.destroy()

        latest = self._latest_by_url()

        query = self.search_var.get().lower().strip()

        visible = [
            url for url in self.websites
            if query in url.lower()
        ]

        if not visible:

            ctk.CTkLabel(
                self.site_rows,
                text="No websites yet. Add a URL to start monitoring.",
                text_color=MUTED
            ).pack(pady=28)

            return

        for url in visible:

            item = latest.get(url, {})

            status = item.get("status", "PENDING")

            color = (
                ACCENT if status == "UP"
                else RED if status == "DOWN"
                else AMBER
            )

            response = item.get("response_ms")

            response_text = (
                f"{response:.0f} ms"
                if isinstance(response, (int, float))
                else "—"
            )

            row = ctk.CTkFrame(
                self.site_rows,
                fg_color=PANEL_ALT,
                corner_radius=7
            )

            row.pack(fill="x", pady=3)

            row.grid_columnconfigure(0, weight=3)
            row.grid_columnconfigure(1, weight=1)
            row.grid_columnconfigure(2, weight=1)
            row.grid_columnconfigure(3, weight=1)

            ctk.CTkButton(
                row,
                text=url,
                anchor="w",
                fg_color="transparent",
                hover_color="#223550",
                text_color=TEXT,
                command=lambda value=url: self._select_site(value)
            ).grid(
                row=0,
                column=0,
                sticky="ew",
                padx=(6, 2),
                pady=7
            )

            ctk.CTkLabel(
                row,
                text=f"● {status}",
                text_color=color
            ).grid(row=0, column=1, sticky="w")

            ctk.CTkLabel(
                row,
                text=item.get("status_code", "—"),
                text_color=MUTED
            ).grid(row=0, column=2, sticky="w")

            ctk.CTkLabel(
                row,
                text=response_text,
                text_color=TEXT
            ).grid(row=0, column=3, sticky="w")

    def _select_site(self, url):

        self.selected_url = url

        self.selection_label.configure(
            text=f"Selected: {url}"
        )

        self._refresh_sites()

    def _refresh_kpis(self):

        latest = self._latest_by_url()

        online = sum(
            latest.get(url, {}).get("status") == "UP"
            for url in self.websites
        )

        offline = sum(
            latest.get(url, {}).get("status") == "DOWN"
            for url in self.websites
        )

        timings = [
            item["response_ms"]
            for item in self.history
            if isinstance(item.get("response_ms"), (int, float))
        ]

        average = (
            sum(timings[:30]) / min(len(timings), 30)
            if timings else None
        )

        self.kpi_cards[0][0].configure(
            text=str(len(self.websites))
        )

        self.kpi_cards[0][1].configure(
            text="Websites in your monitor"
        )

        self.kpi_cards[1][0].configure(
            text=str(online)
        )

        self.kpi_cards[1][1].configure(
            text="Responding normally"
        )

        self.kpi_cards[2][0].configure(
            text=str(offline)
        )

        self.kpi_cards[2][1].configure(
            text="Unreachable / server errors"
        )

        self.kpi_cards[3][0].configure(
            text=f"{average:.0f} ms" if average is not None else "—"
        )

        self.kpi_cards[3][1].configure(
            text="Average of recent checks"
        )

    def _refresh_activity(self):

        for child in self.activity_list.winfo_children():
            child.destroy()

        if not self.history:

            ctk.CTkLabel(
                self.activity_list,
                text="No monitoring activity yet.",
                text_color=MUTED
            ).pack(pady=18)

            return

        for item in self.history[:8]:

            color = ACCENT if item.get("status") == "UP" else RED

            row = ctk.CTkFrame(
                self.activity_list,
                fg_color="transparent"
            )

            row.pack(fill="x", pady=3)

            ctk.CTkLabel(
                row,
                text="●",
                text_color=color
            ).pack(side="left", padx=(4, 10))

            ctk.CTkLabel(
                row,
                text=item.get("url", ""),
                text_color=TEXT,
                anchor="w"
            ).pack(side="left", fill="x", expand=True)

            ctk.CTkLabel(
                row,
                text=f'{item.get("status", "")}  ·  {item.get("checked_at", "")}',
                text_color=MUTED
            ).pack(side="right", padx=8)

    # --------------------------------------------------
    # RESPONSE CHART
    # --------------------------------------------------

    def _draw_chart(self):

        if not hasattr(self, "chart"):
            return

        canvas = self.chart
        canvas.delete("all")

        width = max(canvas.winfo_width(), 250)
        height = max(canvas.winfo_height(), 180)

        left, right = 42, width - 16
        top, bottom = 18, height - 32

        values = [
            item.get("response_ms")
            for item in reversed(self.history)
            if isinstance(item.get("response_ms"), (int, float))
        ][:18]

        for step in range(4):

            y = top + (bottom - top) * step / 3

            canvas.create_line(
                left, y, right, y,
                fill=BORDER,
                dash=(2, 4)
            )

        if len(values) < 2:

            canvas.create_text(
                width / 2,
                height / 2,
                text="Run a few checks to build your response-time chart",
                fill=MUTED
            )

            return

        max_value = max(max(values), 100)

        points = []

        for index, value in enumerate(values):

            x = left + (right - left) * index / (len(values) - 1)

            y = bottom - (value / max_value) * (bottom - top)

            points.extend([x, y])

        for index in range(4):

            label = f"{max_value * (3 - index) / 3:.0f}"

            y = top + (bottom - top) * index / 3

            canvas.create_text(
                left - 8,
                y,
                text=label,
                fill=MUTED,
                anchor="e"
            )

        canvas.create_line(
            *points,
            fill=ACCENT,
            width=2,
            smooth=True
        )

        for index in range(0, len(points), 2):

            canvas.create_oval(
                points[index] - 3,
                points[index + 1] - 3,
                points[index] + 3,
                points[index + 1] + 3,
                fill=ACCENT,
                outline=ACCENT
            )

    # --------------------------------------------------
    # ADD WEBSITE
    # --------------------------------------------------

    def _add_dialog(self):

        dialog = ctk.CTkToplevel(self.root)

        dialog.title("Add website")
        dialog.geometry("430x210")
        dialog.resizable(False, False)
        dialog.configure(fg_color=PANEL)
        dialog.transient(self.root)
        dialog.grab_set()

        ctk.CTkLabel(
            dialog,
            text="Add a website to monitor",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=TEXT
        ).pack(anchor="w", padx=24, pady=(22, 5))

        ctk.CTkLabel(
            dialog,
            text="Enter a domain or full HTTP/HTTPS URL.",
            text_color=MUTED
        ).pack(anchor="w", padx=24, pady=(0, 12))

        entry = ctk.CTkEntry(
            dialog,
            placeholder_text="https://www.example.com",
            height=38
        )

        entry.pack(fill="x", padx=24)
        entry.focus_set()

        def add():

            try:
                url = normalize_url(entry.get())

            except ValueError as error:

                messagebox.showerror(
                    "Invalid website",
                    str(error),
                    parent=dialog
                )

                return

            if url in self.websites:

                messagebox.showinfo(
                    "Already added",
                    "This website is already monitored.",
                    parent=dialog
                )

                return

            self.websites.append(url)

            self._save()
            dialog.destroy()
            self._refresh_all()

        ctk.CTkButton(
            dialog,
            text="Add website",
            fg_color=ACCENT,
            hover_color="#27A987",
            text_color="#071A19",
            command=add
        ).pack(anchor="e", padx=24, pady=16)

        entry.bind("<Return>", lambda _event: add())

    # --------------------------------------------------
    # WEBSITE CHECKING
    # --------------------------------------------------

    def check_selected(self):

        if not self.selected_url:

            messagebox.showinfo(
                "Select a website",
                "Click a website row first."
            )

            return

        self._start_checks([self.selected_url])

    def check_all(self):

        self._start_checks(list(self.websites))

    def _start_checks(self, urls):

        if self.busy:
            return

        if not urls:

            messagebox.showinfo(
                "No websites",
                "Add at least one website first."
            )

            return

        self.busy = True

        threading.Thread(
            target=self._worker,
            args=(urls,),
            daemon=True
        ).start()

    def _worker(self, urls):

        for url in urls:
            self.result_queue.put(check_website(url))

        self.result_queue.put(None)

    def _process_queue(self):

        changed = False

        try:

            while True:

                result = self.result_queue.get_nowait()

                if result is None:

                    self.busy = False
                    changed = True
                    continue

                self.history.insert(
                    0,
                    {
                        "url": result.url,
                        "status": result.status,
                        "status_code": result.status_code,
                        "response_ms": result.response_ms,
                        "checked_at": result.checked_at,
                        "details": result.details
                    }
                )

                self.history = self.history[:500]

                changed = True

        except queue.Empty:
            pass

        if changed:

            self._save()
            self._refresh_all()

        self.root.after(150, self._process_queue)

    # --------------------------------------------------
    # AUTO MONITORING
    # --------------------------------------------------

    def _toggle_auto(self):

        self.auto_enabled = not self.auto_enabled

        if self.auto_enabled:

            self.auto_button.configure(
                text="●  Auto-monitor: On",
                fg_color="#1D5C50"
            )

            self._auto_tick()

        else:

            self.auto_button.configure(
                text="○  Auto-monitor: Off",
                fg_color=PANEL_ALT
            )

            if self.auto_job:

                self.root.after_cancel(self.auto_job)
                self.auto_job = None

    def _auto_tick(self):

        if not self.auto_enabled:
            return

        self.check_all()

        self.auto_job = self.root.after(
            60_000,
            self._auto_tick
        )

    # --------------------------------------------------
    # CSV EXPORT
    # --------------------------------------------------

    def export_csv(self):

        if not self.history:

            messagebox.showinfo(
                "No history",
                "Run at least one check before exporting."
            )

            return

        filename = filedialog.asksaveasfilename(
            title="Export monitoring history",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"uptime-history-{datetime.now():%Y%m%d-%H%M%S}.csv"
        )

        if not filename:
            return

        fields = [
            "checked_at",
            "url",
            "status",
            "status_code",
            "response_ms",
            "details"
        ]

        try:

            with open(
                filename,
                "w",
                newline="",
                encoding="utf-8-sig"
            ) as file:

                writer = csv.DictWriter(
                    file,
                    fieldnames=fields
                )

                writer.writeheader()
                writer.writerows(self.history)

            messagebox.showinfo(
                "Export complete",
                f"History exported to:\n{filename}"
            )

        except OSError as error:

            messagebox.showerror(
                "Export failed",
                str(error)
            )

    # --------------------------------------------------
    # SAVE DATA
    # --------------------------------------------------

    def _save(self):

        try:

            save_data(
                {
                    "websites": self.websites,
                    "history": self.history
                }
            )

        except OSError:

            messagebox.showwarning(
                "Storage warning",
                "Could not save local monitoring data."
            )


def main():

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    root = ctk.CTk()

    UptimeMonitorApp(root)

    root.mainloop()
