# Parsing of benchmark CSV output and chart settings shared by make_excel.py
# and make_images.py.
#
# Copyright 2026 Joaquin M Lopez Munoz.
# Distributed under the Boost Software License, Version 1.0.
# (See accompanying file LICENSE_1_0.txt or copy at
# http://www.boost.org/LICENSE_1_0.txt)

import io
import os
import re

# Runs per row, as in benchmark_push_back.cpp (41 for the first n, -10 per row).
TRIES = [41, 31, 21, 11]
LINEAR_TABLES = {"cold growth", "warm growth", "cold reserve", "warm reserve"}
# One color per config, in command-line order (colorblind-checked).
COLORS = ["2A78D6", "EB6834", "1BAF7A", "EDA100", "E87BA4", "008300"]
AXIS_COLOR = "404040"

def normalize_type(name):
  return re.sub(r"^(struct|class)\s+", "", name.strip())

def parse(path):
  """Returns {value_type: {table: [(n, std, vrt), ...]}} (in file order)."""
  with io.open(path, "rb") as f:
    raw = f.read()
  enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
  result, vt, table = {}, None, None
  for line in raw.decode(enc).splitlines():
    line = line.strip()
    if not line:
      continue
    if line.startswith("value_type ="):
      vt = normalize_type(line.split("=", 1)[1])
      result[vt] = {}
    elif line.startswith("n;"):
      continue
    elif re.match(r"^[0-9]+;", line):
      n, std, vrt = line.split(";")[:3]
      result[vt][table].append((int(n), float(std), float(vrt)))
    else:
      table = line
      result[vt][table] = []
  return result

def load(value_type, csv_files):
  """Returns ([(config, {table: rows})...], [table, ...]) for value_type.
  The config name is the parent directory of each CSV file."""
  configs = []
  for path in csv_files:
    cfg = os.path.basename(os.path.dirname(os.path.abspath(path)))
    data = parse(path)
    if value_type not in data:
      raise SystemExit("value_type {} not found in {}".format(value_type, path))
    configs.append((cfg, data[value_type]))

  tables = list(configs[0][1].keys())
  for cfg, data in configs:
    if list(data.keys()) != tables:
      raise SystemExit("{}: tables differ from {}".format(cfg, configs[0][0]))
    for table in tables:
      if [r[0] for r in data[table]] != [r[0] for r in configs[0][1][table]]:
        raise SystemExit("{}: n values differ in '{}'".format(cfg, table))
  return configs, tables
