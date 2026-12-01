# Builds an Excel workbook comparing virtual_vector vs std::vector across
# compilers/platforms from the CSV output of the benchmarks.
#
# Copyright 2026 Joaquin M Lopez Munoz.
# Distributed under the Boost Software License, Version 1.0.
# (See accompanying file LICENSE_1_0.txt or copy at
# http://www.boost.org/LICENSE_1_0.txt)

import argparse
import copy

import openpyxl
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.axis import ChartLines
from openpyxl.chart.data_source import AxDataSource, NumData, NumRef, NumVal
from openpyxl.chart.legend import LegendEntry
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from benchmark_data import AXIS_COLOR, COLORS, LINEAR_TABLES, TRIES, load

parser = argparse.ArgumentParser(
  description="Builds an Excel workbook comparing results across compilers")
parser.add_argument("value_type", help="value_type to plot (e.g. int)")
parser.add_argument("excel_file", help="output Excel file")
parser.add_argument("csv_files", nargs="+",
  help="<config>/<benchmark>.csv files; the config name is the parent dir")
args = parser.parse_args()

configs, tables = load(args.value_type, args.csv_files)

FONT = "Arial"
font = Font(name=FONT, size=10)
bold = Font(name=FONT, size=10, bold=True)
italic = Font(name=FONT, size=9, italic=True, color="595959")
header_fill = PatternFill("solid", fgColor="D9E1F2")
thin = Side(style="thin", color="BFBFBF")
box = Border(left=thin, right=thin, top=thin, bottom=thin)
center = Alignment(horizontal="center", vertical="center", wrap_text=True)

def axis_line():
  return LineProperties(solidFill=AXIS_COLOR, w=9525)

def num_cache(values, fmt="General"):
  return NumData(formatCode=fmt, ptCount=len(values),
                 pt=[NumVal(idx=i, v=v) for i, v in enumerate(values)])

def sheet_title(table):
  return table.replace(",", "")[:31]

wb = openpyxl.Workbook()
wb.remove(wb.active)
ncfg = len(configs)

for table in tables:
  ws = wb.create_sheet(sheet_title(table))
  ws.sheet_view.showGridLines = False
  rows = configs[0][1][table]
  nrows = len(rows)
  first, last = 3, 3 + nrows - 1

  # Ratio block (chart source): A = n, B.. = vrt/std per config.
  ws.cell(row=1, column=1, value="vrt/std")
  ws.merge_cells(start_row=1, start_column=1, end_row=1,
                 end_column=1 + ncfg)
  ws.cell(row=2, column=1, value="n")
  # Raw timings block: two columns (std, vrt) per config.
  raw0 = ncfg + 3
  ws.cell(row=1, column=raw0, value="time (ms)")
  ws.merge_cells(start_row=1, start_column=raw0, end_row=1,
                 end_column=raw0 + 2 * ncfg - 1)

  for i, (cfg, data) in enumerate(configs):
    ws.cell(row=2, column=2 + i, value=cfg)
    cs, cv = raw0 + 2 * i, raw0 + 2 * i + 1
    ws.cell(row=2, column=cs, value=cfg + "\nstd::vector")
    ws.cell(row=2, column=cv, value=cfg + "\nvirtual_vector")
    for j, (n, std, vrt) in enumerate(data[table]):
      r = first + j
      ws.cell(row=r, column=1, value=n).number_format = "#,##0"
      ws.cell(row=r, column=cs, value=std).number_format = "0.0000"
      ws.cell(row=r, column=cv, value=vrt).number_format = "0.0000"
      ratio = ws.cell(row=r, column=2 + i, value="={}{}/{}{}".format(
        get_column_letter(cv), r, get_column_letter(cs), r))
      ratio.number_format = "0.000"

  for row in ws.iter_rows(min_row=1, max_row=last,
                          max_col=raw0 + 2 * ncfg - 1):
    for c in row:
      if c.column == ncfg + 2:
        continue
      c.font = bold if c.row <= 2 else font
      c.border = box
      if c.row <= 2:
        c.fill = header_fill
        c.alignment = center
  ws.row_dimensions[2].height = 27
  ws.column_dimensions["A"].width = 12
  for col in range(2, 2 + ncfg):
    ws.column_dimensions[get_column_letter(col)].width = 12
  ws.column_dimensions[get_column_letter(ncfg + 2)].width = 3
  for col in range(raw0, raw0 + 2 * ncfg):
    ws.column_dimensions[get_column_letter(col)].width = 15

  stat = "minimum" if "max latency" in table else "median"
  note = ws.cell(row=last + 1, column=1, value=(
    "value_type = {}. vrt/std < 1: virtual_vector faster. "
    "Times (ms) are the {} of {} runs for n = {} respectively.").format(
      args.value_type, stat, ", ".join(str(t) for t in TRIES),
      ", ".join("{:,}".format(r[0]) for r in rows)))
  note.font = italic

  # Clustered column chart: categories = n, one series per config.
  chart = BarChart()
  chart.type = "col"
  chart.grouping = "clustered"
  chart.overlap = -10
  chart.gapWidth = 80
  chart.roundedCorners = False
  chart.title = "{} (value_type = {})".format(table, args.value_type)
  chart.title.overlay = False
  chart.add_data(Reference(ws, min_col=2, max_col=1 + ncfg,
                           min_row=2, max_row=last), titles_from_data=True)
  chart.set_categories(Reference(ws, min_col=1, min_row=first,
                                 max_row=last))
  for i, s in enumerate(chart.series):
    s.invertIfNegative = False
    s.graphicalProperties.solidFill = COLORS[i % len(COLORS)]
    s.graphicalProperties.line.noFill = True

  chart.y_axis.title = "virtual_vector / std::vector"
  chart.y_axis.title.overlay = False
  if table in LINEAR_TABLES:
    chart.y_axis.scaling.min = 0
    chart.y_axis.number_format = "0.0"
  else:
    chart.y_axis.scaling.logBase = 10
    chart.y_axis.number_format = "General"
  chart.y_axis.majorGridlines = ChartLines()
  if table not in LINEAR_TABLES:
    chart.y_axis.minorGridlines = ChartLines(spPr=GraphicalProperties(
      ln=LineProperties(solidFill="D9D9D9", w=6350)))
    chart.y_axis.minorTickMark = "none"
  chart.y_axis.spPr = GraphicalProperties(ln=axis_line())
  chart.y_axis.delete = False
  chart.x_axis.title = "Number of elements"
  chart.x_axis.title.overlay = False
  chart.x_axis.number_format = "#,##0"
  chart.x_axis.delete = False
  chart.x_axis.axPos = "b"
  # Category axis crosses the value axis at 1, so bars grow up
  # (virtual_vector slower) or down (faster) from parity; labels at bottom.
  chart.x_axis.crosses = None
  chart.x_axis.crossesAt = 1
  chart.x_axis.tickLblPos = "low"
  chart.x_axis.spPr = GraphicalProperties(
    ln=LineProperties(solidFill=AXIS_COLOR, w=15875))

  # Invisible series on a secondary, unlabeled axis crossing at the right
  # end, just to draw a vertical line there mirroring the left axis.
  right = LineChart()
  right.add_data(Reference(ws, min_col=2, min_row=2, max_row=last),
                 titles_from_data=True)
  right.series[0].graphicalProperties.line.noFill = True
  right.series[0].marker.symbol = "none"
  right.y_axis.axId = 200
  right.y_axis.scaling = copy.deepcopy(chart.y_axis.scaling)
  right.y_axis.crosses = "max"
  right.y_axis.majorGridlines = None
  right.y_axis.majorTickMark = "none"
  right.y_axis.minorTickMark = "none"
  right.y_axis.number_format = ";;;"
  right.y_axis.spPr = GraphicalProperties(ln=axis_line())
  right.y_axis.delete = False
  chart += right

  # Excel ignores the legend entry deletion above unless series carry
  # numeric caches (openpyxl writes none).
  cache_cfgs = [cfg_data for _, cfg_data in configs] + [configs[0][1]]
  for s, data in zip(chart.series + right.series, cache_cfgs):
    s.val.numRef.numCache = num_cache(
      [vrt / std for _, std, vrt in data[table]])
    s.cat = AxDataSource(numRef=NumRef(
      f=chart.series[0].cat.numRef.f,
      numCache=num_cache([n for n, _, _ in rows], "#,##0")))

  chart.legend.position = "r"
  chart.legend.overlay = False
  chart.legend.legendEntry = [LegendEntry(idx=ncfg, delete=True)]
  chart.graphical_properties = GraphicalProperties(
    ln=LineProperties(noFill=True))
  chart.width, chart.height = 20, 11
  ws.add_chart(chart, "A{}".format(last + 3))

wb.save(args.excel_file)
print("written", args.excel_file, "with sheets", wb.sheetnames)
