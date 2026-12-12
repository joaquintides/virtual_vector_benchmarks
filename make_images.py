# Draws PNG charts comparing virtual_vector vs std::vector across
# compilers/platforms from the CSV output of the benchmarks, one per table,
# in the same style as the charts built by make_excel.py.
#
# Copyright 2026 Joaquin M Lopez Munoz.
# Distributed under the Boost Software License, Version 1.0.
# (See accompanying file LICENSE_1_0.txt or copy at
# http://www.boost.org/LICENSE_1_0.txt)

import argparse
import math
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import (
  FuncFormatter, LogLocator, MaxNLocator, NullFormatter)

from benchmark_data import AXIS_COLOR, COLORS, LINEAR_TABLES, load

parser = argparse.ArgumentParser(
  description="Draws PNG charts comparing results across compilers")
parser.add_argument("value_type", help="value_type to plot (e.g. int)")
parser.add_argument("out_dir", help="output directory for the PNG files")
parser.add_argument("csv_files", nargs="+",
  help="<config>/<benchmark>.csv files; the config name is the parent dir")
args = parser.parse_args()

configs, tables = load(args.value_type, args.csv_files)
os.makedirs(args.out_dir, exist_ok=True)

TEXT = "#262626"
MUTED = "#595959"
GRID = "#D9D9D9"
MINOR_GRID = "#EEEEEE"

plt.rcParams.update({
  "font.family": "sans-serif",
  "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
  "font.size": 10,
  "text.color": TEXT,
  "axes.labelcolor": TEXT,
  "xtick.color": MUTED,
  "ytick.color": MUTED,
})

def file_name(table):
  return re.sub(r"[^a-z0-9]+", "_", table.lower()).strip("_") + ".png"

def plain_number(v, _pos=None):
  return "{:g}".format(v)

ncfg = len(configs)
group_width = 0.6
bar_width = group_width / ncfg

for table in tables:
  ns = [r[0] for r in configs[0][1][table]]
  ratios = [[vrt / std for _, std, vrt in data[table]] for _, data in configs]
  log = table not in LINEAR_TABLES

  fig, ax = plt.subplots(figsize=(8, 4.4), dpi=150)

  # Bars start at parity (1) and grow up (virtual_vector slower) or down
  # (virtual_vector faster).
  for i, ((cfg, _), values) in enumerate(zip(configs, ratios)):
    xs = [j - group_width / 2 + (i + 0.5) * bar_width for j in range(len(ns))]
    ax.bar(xs, [v - 1 for v in values], bottom=1, width=bar_width,
           color="#" + COLORS[i % len(COLORS)], edgecolor="white",
           linewidth=1, label=cfg, zorder=3)

  all_values = [v for values in ratios for v in values]
  if log:
    ax.set_yscale("log")
    lo = 10 ** math.floor(math.log10(min(all_values + [1])))
    hi = 10 ** math.ceil(math.log10(max(all_values + [1])))
    if hi == lo:
      hi *= 10
    ax.set_ylim(lo, hi)
    ax.yaxis.set_major_formatter(FuncFormatter(plain_number))
    ax.yaxis.set_minor_locator(LogLocator(base=10, subs=range(2, 10)))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.grid(axis="y", which="minor", color=MINOR_GRID, linewidth=0.6,
            zorder=0)
  else:
    ax.set_ylim(0, max(all_values + [1]) * 1.08)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=8, steps=[1, 2, 5, 10]))
    ax.yaxis.set_major_formatter(FuncFormatter(plain_number))
  ax.grid(axis="y", which="major", color=GRID, linewidth=0.8, zorder=0)

  ax.axhline(1, color="#" + AXIS_COLOR, linewidth=1.25, zorder=4)
  ax.set_xticks(range(len(ns)))
  ax.set_xticklabels(["{:,}".format(n) for n in ns])
  ax.set_xlim(-0.5, len(ns) - 0.5)
  ax.tick_params(axis="x", length=0)
  ax.tick_params(axis="y", which="both", length=0)
  for side in ("top", "bottom"):
    ax.spines[side].set_visible(False)
  for side in ("left", "right"):
    ax.spines[side].set_color("#" + AXIS_COLOR)
    ax.spines[side].set_linewidth(0.75)

  ax.set_title("{} (value_type = {})".format(table, args.value_type),
               fontsize=11, fontweight="bold", pad=10)
  ax.set_xlabel("Number of elements", fontweight="bold", labelpad=8)
  ax.set_ylabel("virtual_vector / std::vector", fontweight="bold",
                labelpad=8)
  ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False,
            handlelength=1, handleheight=1)

  fig.tight_layout()
  # Thin frame around the whole image (README HTML can't add borders).
  # Half the line falls outside the canvas: ~2 px remain at full size,
  # a hairline when shown at width 440.
  fig.patch.set_edgecolor("#" + AXIS_COLOR)
  fig.patch.set_linewidth(1)
  path = os.path.join(args.out_dir, file_name(table))
  fig.savefig(path, facecolor="white", edgecolor=fig.patch.get_edgecolor())
  plt.close(fig)
  print("written", path)
