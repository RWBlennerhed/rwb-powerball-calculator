# ============================================================
# Powerball Calculator v1.5
# Concept & Design: © 2026 Robert William Blennerhed
# Developed in collaboration with ChatGPT (OpenAI)
# ============================================================

"""
Powerball Calculator v1.5
© 2026 Robert William Blennerhed

Description:
The Powerball Calculator is a statistical analysis tool designed
to generate Powerball number combinations based on historical draw data.

The application retrieves official draw results from NY Open Data and
generates new combinations while automatically excluding all previously
drawn results. It also provides block distribution analysis (1–23,
24–46, 47–69) and odd/even statistical filtering.

Purpose:
Educational, analytical, and statistical exploration only.

Disclaimer of Liability:
This application does NOT predict future lottery results and does NOT
increase the probability of winning. Lottery outcomes are random and
independent events. Past results do not influence future draws.

Any gambling activity or use involving real money is entirely at the
user's own risk. The author assumes no responsibility for financial loss,
damages, or consequences resulting from the use or misuse of this app.
"""

import tkinter as tk
from tkinter import messagebox
import random
import csv
import os
from datetime import datetime
from urllib.request import urlopen

# ============================================================
# Settings / Files
# ============================================================

LOCAL_CSV = "powerball_history.csv"
EXPORT_FOLDER = "."  # e.g. "/storage/emulated/0/Download"

NY_OPEN_DATA_URL = "https://data.ny.gov/resource/d6yy-54nr.csv?$limit=50000"

WHITE_MIN, WHITE_MAX = 1, 69
PB_MIN, PB_MAX = 1, 26

# Filter history start date (Powerball changed to 1-69 on 2015-10-04)
START_DATE = "2015-10-04"
START_DATE_DT = datetime.fromisoformat(START_DATE)

# System limits
MAX_GENERATED_ROWS = 50
PRICE_PER_ROW = 2.0  # change to your local row price

# ============================================================
# Helpers
# ============================================================

def block_id(n: int) -> int:
    # 1–23 => 1, 24–46 => 2, 47–69 => 3
    if 1 <= n <= 23:
        return 1
    if 24 <= n <= 46:
        return 2
    return 3

def generate_all_block_combos_50():
    """
    Generates all a-b-c combos where a+b+c=5
    ordered from 5-0-0 ... 0-0-5.
    """
    combos = []
    for a in range(5, -1, -1):
        for b in range(5 - a, -1, -1):
            c = 5 - a - b
            combos.append(f"{a}-{b}-{c}")
    return combos

BLOCK_BUTTONS = generate_all_block_combos_50()

ODD_EVEN_PRESETS = [
    ("All", None),
    ("0O-5E", (0, 5)),
    ("1O-4E", (1, 4)),
    ("2O-3E", (2, 3)),
    ("3O-2E", (3, 2)),
    ("4O-1E", (4, 1)),
    ("5O-0E", (5, 0)),
]

def odd_even_signature(nums):
    odds = sum(1 for n in nums if n % 2 == 1)
    evens = 5 - odds
    return f"{odds}O - {evens}E"

def block_signature(nums):
    b1 = sum(1 for n in nums if block_id(n) == 1)
    b2 = sum(1 for n in nums if block_id(n) == 2)
    b3 = sum(1 for n in nums if block_id(n) == 3)
    return f"{b1}-{b2}-{b3}"

def parse_winning_numbers_field(s: str):
    """
    NY dataset 'Winning Numbers' often looks like:
    "01 02 03 04 05 06" (5 white + powerball)
    """
    parts = s.strip().replace(",", " ").split()
    nums = []
    for p in parts:
        try:
            nums.append(int(p))
        except Exception:
            pass
    if len(nums) < 6:
        return None
    white = sorted(nums[:5])
    pb = nums[5]
    return white, pb

def safe_parse_draw_date(s: str):
    if not s:
        return None
    s = s.strip()
    try:
        if "T" in s:
            s = s.split("T")[0]
        return datetime.fromisoformat(s)
    except Exception:
        return None

# ============================================================
# CSV Handling
# ============================================================

def load_history(path: str):
    """
    Reads local CSV.
    Columns: draw_date,w1,w2,w3,w4,w5,pb
    Returns: set((w1..w5,pb)) and list(rows)
    """
    history_set = set()
    rows = []
    if not os.path.exists(path):
        return history_set, rows

    try:
        with open(path, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                try:
                    white = sorted([int(r["w1"]), int(r["w2"]), int(r["w3"]), int(r["w4"]), int(r["w5"])])
                    pb = int(r["pb"])
                    tup = tuple(white + [pb])
                    history_set.add(tup)
                    rows.append({"draw_date": r.get("draw_date", ""), "white": white, "pb": pb})
                except Exception:
                    continue
    except Exception:
        pass

    return history_set, rows

def save_history(path: str, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        fieldnames = ["draw_date", "w1", "w2", "w3", "w4", "w5", "pb"]
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            white = r["white"]
            w.writerow({
                "draw_date": r.get("draw_date", ""),
                "w1": white[0], "w2": white[1], "w3": white[2], "w4": white[3], "w5": white[4],
                "pb": r["pb"]
            })

def fetch_latest_history_from_web():
    """
    Downloads NY Open Data CSV and filters from START_DATE (2015-10-04).
    """
    rows = []
    with urlopen(NY_OPEN_DATA_URL, timeout=20) as resp:
        data = resp.read().decode("utf-8", errors="ignore").splitlines()
        reader = csv.DictReader(data)
        for r in reader:
            draw_date = r.get("Draw Date") or r.get("draw_date") or r.get("draw_date ")
            winning = r.get("Winning Numbers") or r.get("winning_numbers") or r.get("Winning_Numbers")
            if not winning:
                continue

            dt = safe_parse_draw_date(draw_date or "")
            if dt is None or dt < START_DATE_DT:
                continue

            parsed = parse_winning_numbers_field(winning)
            if not parsed:
                continue
            white, pb = parsed

            if any(n < WHITE_MIN or n > WHITE_MAX for n in white):
                continue
            if pb < PB_MIN or pb > PB_MAX:
                continue

            rows.append({"draw_date": draw_date or "", "white": white, "pb": pb})

    # remove duplicates
    uniq = {}
    for r in rows:
        key = tuple(r["white"] + [r["pb"]])
        uniq[key] = r
    rows = list(uniq.values())

    # sort by date
    rows.sort(key=lambda x: safe_parse_draw_date(x.get("draw_date", "")) or datetime(1900, 1, 1))
    return rows

# ============================================================
# App
# ============================================================

class PowerballCalculator:
    def __init__(self, root):
        self.root = root
        self.root.title("Powerball Calculator")

        # data
        self.history_set, self.history_rows = load_history(LOCAL_CSV)

        # ---- Title ----
        title_frame = tk.Frame(self.root)
        title_frame.pack(fill="x", pady=(10, 7))

        tk.Label(
            title_frame,
            text="POWERBALL CALCULATOR",
            font=("Arial", 10, "bold"),
            fg="#D40000"
        ).pack(pady=(12, 0))

        tk.Label(
            title_frame,
            text="Version 1.5",
            font=("Arial", 8),
            fg="darkred"
        ).pack()

        tk.Frame(self.root, height=2, bg="black").pack(fill="x", padx=20, pady=(6, 10))

        # ---- Listbox + scrollbar ----
        top_frame = tk.Frame(self.root)
        top_frame.pack(fill="both", expand=False, padx=10, pady=10)

        self.listbox = tk.Listbox(top_frame, height=6, font=("Arial", 9))
        self.listbox.pack(side="left", fill="both", expand=True)

        sb = tk.Scrollbar(top_frame, orient="vertical", command=self.listbox.yview)
        sb.pack(side="right", fill="y")
        self.listbox.configure(yscrollcommand=sb.set)

        # ---- Odd/Even filter ----
        filter_frame = tk.Frame(self.root)
        filter_frame.pack(fill="x", padx=10)

        self.filter_var = tk.StringVar(value="All")
        row1 = tk.Frame(filter_frame); row1.pack(anchor="w")
        row2 = tk.Frame(filter_frame); row2.pack(anchor="w")

        for i, (label, _preset) in enumerate(ODD_EVEN_PRESETS):
            parent = row1 if i <= 3 else row2
            tk.Radiobutton(parent, text=label, value=label, variable=self.filter_var).pack(side="left", padx=6, pady=2)

        # ---- Header buttons ----
        header_btns = tk.Frame(self.root)
        header_btns.pack(fill="x", padx=10, pady=8)

        tk.Button(header_btns, text="Latest data", command=self.on_fetch_latest).pack(side="left", padx=6, ipadx=10, ipady=6)
        tk.Button(header_btns, text="Statistics", command=self.on_stats).pack(side="left", padx=6, ipadx=10, ipady=6)
        tk.Button(header_btns, text="Export to CSV", command=self.on_export).pack(side="left", padx=6, ipadx=10, ipady=6)

        # ---- Block buttons ----
        self.create_block_buttons()

        # ---- Footer status (ONE single status line) ----
        self.status_var = tk.StringVar()
        self.status = tk.Label(self.root, textvariable=self.status_var, anchor="w")
        self.status.pack(fill="x", padx=10, pady=(8, 2))

        # ---- Copyright ----
        tk.Label(
            self.root,
            text="© 2026 Robert William Blennerhed. All rights reserved.",
            font=("Arial", 8, "bold italic"),
            fg="green"
        ).pack(pady=(0, 6))

        # initial update (now listbox exists)
        self.update_status()

    # -------------------------
    # Status helpers
    # -------------------------
    def sync_generated_count(self):
        # safest: always count from listbox
        return self.listbox.size()

    def update_status(self):
        generated = self.sync_generated_count()

        start_date = "-"
        if self.history_rows:
            start_date = self.history_rows[0].get("draw_date", "") or "-"
            if "T" in start_date:
                start_date = start_date.split("T")[0]

        total_cost = generated * PRICE_PER_ROW

        self.status_var.set(
            #f"History excluded: {len(self.history_set)} rows | "
            f"Generated: {generated}/{MAX_GENERATED_ROWS} | "
            f"Cost: ${total_cost:.2f} | "
            f"Start: {start_date}"
        )

    # -------------------------
    # UI: block grid + actions under
    # -------------------------
    def create_block_buttons(self):
        combo_frame = tk.Frame(self.root)
        combo_frame.pack(pady=5, padx=10)

        row = 0
        col = 0

        for combo in BLOCK_BUTTONS:
            tk.Button(
                combo_frame,
                text=combo,
                width=10,
                height=2,
                command=lambda c=combo: self.on_block_combo_clicked(c)
            ).grid(row=row, column=col, padx=6, pady=6)

            col += 1
            if col > 2:  # 3 per row
                col = 0
                row += 1

        action_frame = tk.Frame(self.root)
        action_frame.pack(pady=10)

        tk.Button(action_frame, text="Remove selected", command=self.remove_selected).pack(side="left", padx=10, ipadx=10, ipady=6)
        tk.Button(action_frame, text="Clear all", command=self.clear_all).pack(side="left", padx=10, ipadx=10, ipady=6)

    # -------------------------
    # Generator / Filters
    # -------------------------
    def get_filter_target(self):
        label = self.filter_var.get()
        for l, preset in ODD_EVEN_PRESETS:
            if l == label:
                return preset  # None or (odds, evens)
        return None

    def on_block_combo_clicked(self, combo_text: str):
        # hard limit
        if self.sync_generated_count() >= MAX_GENERATED_ROWS:
            messagebox.showwarning("Limit reached", f"Max rows reached ({MAX_GENERATED_ROWS}). Clear or remove rows to continue.")
            return

        try:
            a, b, c = combo_text.split("-")
            a, b, c = int(a), int(b), int(c)
        except Exception:
            messagebox.showerror("Error", f"Could not parse combo: {combo_text}")
            return

        target_oe = self.get_filter_target()
        row = self.generate_row_excluding_history(a, b, c, target_oe)

        if not row:
            messagebox.showwarning("No row", "Could not find a new row not in history (too many tries).")
            return

        white, pb = row
        s = (
            f"{white[0]:02d}-{white[1]:02d}-{white[2]:02d}-{white[3]:02d}-{white[4]:02d}  "
            f"PB:{pb:02d}   (block {combo_text}, {odd_even_signature(white)})"
        )
        self.listbox.insert("end", s)

        # IMPORTANT: update footer after adding
        self.update_status()

    def generate_row_excluding_history(self, b1_count, b2_count, b3_count, target_oe):
        max_tries = 30000

        block1 = list(range(1, 24))
        block2 = list(range(24, 47))
        block3 = list(range(47, 70))

        for _ in range(max_tries):
            white = []
            white += random.sample(block1, b1_count)
            white += random.sample(block2, b2_count)
            white += random.sample(block3, b3_count)
            white = sorted(white)

            if target_oe is not None:
                odds_req, evens_req = target_oe
                odds = sum(1 for n in white if n % 2 == 1)
                evens = 5 - odds
                if odds != odds_req or evens != evens_req:
                    continue

            pb = random.randint(PB_MIN, PB_MAX)
            tup = tuple(white + [pb])
            if tup in self.history_set:
                continue

            return white, pb

        return None

    # -------------------------
    # Listbox actions
    # -------------------------
    def remove_selected(self):
        sel = list(self.listbox.curselection())
        if not sel:
            return
        for idx in reversed(sel):
            self.listbox.delete(idx)
        self.update_status()

    def clear_all(self):
        self.listbox.delete(0, "end")
        self.update_status()

    # -------------------------
    # Buttons
    # -------------------------
    def on_fetch_latest(self):
        try:
            rows = fetch_latest_history_from_web()
            if not rows:
                messagebox.showwarning("No data", "Could not fetch any data.")
                return

            save_history(LOCAL_CSV, rows)

            self.history_set, self.history_rows = load_history(LOCAL_CSV)
            self.update_status()
            messagebox.showinfo("Done", f"Saved {len(self.history_set)} rows (from {START_DATE}) to {LOCAL_CSV}.")
        except Exception as e:
            messagebox.showerror("Error", f"Could not fetch latest data.\n\n{e}")

    def on_stats(self):
        block_counts = {}
        oe_counts = {}

        for r in self.history_rows:
            white = r["white"]
            bs = block_signature(white)
            osig = odd_even_signature(white)
            block_counts[bs] = block_counts.get(bs, 0) + 1
            oe_counts[osig] = oe_counts.get(osig, 0) + 1

        block_sorted = sorted(block_counts.items(), key=lambda x: x[1], reverse=True)
        oe_sorted = sorted(oe_counts.items(), key=lambda x: x[1], reverse=True)

        win = tk.Toplevel(self.root)
        win.title("Statistics")
        win.geometry("900x1200")

        txt = tk.Text(win, wrap="word", font=("Consolas", 11))
        txt.pack(fill="both", expand=True)

        txt.insert("end", f"History rows (from {START_DATE}): {len(self.history_rows)}\n\n")

        txt.insert("end", "Block combinations (descending):\n")
        for k, v in block_sorted:
            txt.insert("end", f"  {k:>5} : {v}\n")

        txt.insert("end", "\nOdd/Even (descending):\n")
        for k, v in oe_sorted:
            txt.insert("end", f"  {k:>6} : {v}\n")

        if block_sorted:
            txt.insert("end", f"\nTop block combo: {block_sorted[0][0]} ({block_sorted[0][1]})\n")
        if oe_sorted:
            txt.insert("end", f"Top odd/even combo: {oe_sorted[0][0]} ({oe_sorted[0][1]})\n")

        txt.configure(state="disabled")

    def on_export(self):
        n = self.listbox.size()
        if n == 0:
            messagebox.showwarning("Empty", "No rows to export.")
            return

        ts = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        outname = os.path.join(EXPORT_FOLDER, f"powerball_generated_{ts}.csv")

        try:
            with open(outname, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["row_text"])
                for i in range(n):
                    w.writerow([self.listbox.get(i)])
            messagebox.showinfo("Export", f"Saved {n} rows to:\n{outname}")
        except Exception as e:
            messagebox.showerror("Error", f"Could not export.\n\n{e}")

# ============================================================
# Main
# ============================================================

if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("400x800")
    app = PowerballCalculator(root)
    root.mainloop()