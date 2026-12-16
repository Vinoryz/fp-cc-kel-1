#!/bin/sh
# perlaptop.sh - placement policy "perlaptop" for vdc-cluster (Kelompok 1, Kobe)
# Turunan spread.sh: VM satu tenant disebar per LAPTOP (host), bukan hanya per node,
# dan VM penting (*-db, ctr-paas-1) diutamakan ke host 1 (PC lab, tidak pernah dicabut).
#
# Settings (environment):
#   SPREAD_WEIGHTS  default "mem=2 cpu=1 steal=1 psi=1 spread=4 anchor=10"
#   ANCHOR_RE       nama VM yang diutamakan ke host 1, default "(-db[0-9]*|^ctr-paas-1)$"
#   CPU_RATIO, MAX_STEAL, MAX_PSI_MEM, MEAS_MARGIN, ALLOW_TCG: sama seperti spread.sh
exec awk -v weights="${SPREAD_WEIGHTS:-mem=2 cpu=1 steal=1 psi=1 spread=4 anchor=10}" \
         -v anchor_re="${ANCHOR_RE:-(-db[0-9]*|^ctr-paas-1)\$}" \
         -v cpu_ratio="${CPU_RATIO:-4}" -v max_steal="${MAX_STEAL:-30}" \
         -v max_psi_mem="${MAX_PSI_MEM:-10}" -v allow_tcg="${ALLOW_TCG:-no}" \
         -v margin="${MEAS_MARGIN:-128}" '
function v(i, k, d) {
  if (!((i, k) in N) || N[i, k] == "-" || N[i, k] == "") return d
  return N[i, k] + 0
}
function clamp(x) { return x < 0 ? 0 : (x > 100 ? 100 : x) }
function host_of(i,   nm, num) {             # nomor PC/laptop tempat node i berada
  if (((i, "host") in N) && N[i, "host"] != "-" && N[i, "host"] != "") return N[i, "host"] ""
  nm = N[i, "name"]
  if (nm == "hub") return "1"
  if (nm ~ /^hv[0-9][0-9][0-9]+$/) { num = substr(nm, 3) + 0; return int(num / 100) "" }
  return ""
}

# ---- the policy ---------------------------------------------------------------------
function policy_filter(i,   need, meas_free) {
  need = R["mem"] + 0
  if (N[i, "kvm"] == "no" && allow_tcg != "yes") return "no KVM inside the spoke (guests would run emulated)"
  meas_free = v(i, "mem_avail", -1)
  if (meas_free >= 0 && meas_free - margin < need)
    return sprintf("measured RAM %d MB free, needs %d + %d margin", meas_free, need, margin)
  if ((v(i, "booked_vcpus", 0) + R["vcpus"]) > v(i, "cpus", 1) * cpu_ratio)
    return sprintf("vCPUs %d + %d > %d x %d", v(i, "booked_vcpus", 0), R["vcpus"], v(i, "cpus", 1), cpu_ratio)
  if (v(i, "steal", 0) > max_steal) return sprintf("steal %d%% > %d%% (the PC underneath is overloaded)", v(i, "steal", 0), max_steal)
  if (v(i, "psi_mem", 0) > max_psi_mem) return sprintf("memory pressure %.1f%% > %d%%", v(i, "psi_mem", 0), max_psi_mem)
  if (v(i, "disk_free", -1) >= 0 && v(i, "disk_free", 0) < R["disk"] * 1.2)
    return sprintf("disk %d MB free < %d MB + 20%%", v(i, "disk_free", 0), R["disk"])
  return ""
}

function policy_score(i,   total, booked_free, meas_free, free_after, want) {
  total = v(i, "mem_total", 1)
  booked_free = total - v(i, "reserve", 512) - v(i, "booked_mem", 0)
  meas_free = v(i, "mem_avail", -1) < 0 ? booked_free : v(i, "mem_avail", 0) - margin
  free_after = (booked_free < meas_free ? booked_free : meas_free) - R["mem"]
  P[i, "mem"]    = 100 * free_after / total
  P[i, "cpu"]    = 100 - v(i, "cpu_busy", 50)
  P[i, "steal"]  = 100 - 3 * v(i, "steal", 5)
  P[i, "psi"]    = 100 - 2 * (v(i, "psi_cpu", 5) + v(i, "psi_mem", 0) + v(i, "psi_io", 0))
  # perlaptop: jauhi LAPTOP yang sudah berisi VM tenant/grup yang sama (3x, spread.sh 0.5x)
  P[i, "spread"] = 100 / (1 + v(i, "tenant_guests", 0) + 3 * v(i, "host_tenant_guests", 0) \
                          + 3 * v(i, "group_guests", 0) + 3 * v(i, "host_group_guests", 0))
  # perlaptop: VM penting diutamakan ke host 1 (PC lab); VM lain netral
  want = (R["name"] ~ anchor_re)
  if (!want) P[i, "anchor"] = 50
  else if (host_of(i) == "1") P[i, "anchor"] = (N[i, "name"] == "hub" ? 80 : 100)
  else P[i, "anchor"] = 0
}

# ---- plumbing: sama persis dengan spread.sh -------------------------------------------
function kv(prefix, i,   j, p) {
  for (j = 2; j <= NF; j++) {
    p = index($j, "=")
    if (p > 1) { if (prefix == "R") R[substr($j, 1, p - 1)] = substr($j, p + 1)
                 else N[i, substr($j, 1, p - 1)] = substr($j, p + 1) }
  }
}
BEGIN {
  np = split(weights, wl, " ")
  for (k = 1; k <= np; k++) { split(wl[k], a, "="); part[k] = a[1]; W[a[1]] = a[2] + 0 }
}
/^#/ || NF == 0 { next }
$1 == "REQUEST" { kv("R"); next }
$1 == "NODE"    { n++; kv("N", n); next }
END {
  m = 0; nskip = 0
  for (i = 1; i <= n; i++) {
    if (N[i, "safe"] != "1") { skip[++nskip] = N[i, "name"] " kit: " N[i, "why"]; continue }
    r = policy_filter(i)
    if (r != "") { skip[++nskip] = N[i, "name"] " " r; continue }
    policy_score(i)
    tot = 0; ws = 0; det = ""
    for (k = 1; k <= np; k++) {
      x = clamp(P[i, part[k]]); tot += W[part[k]] * x; ws += W[part[k]]
      det = det sprintf(" %s=%d", part[k], x)
    }
    S[i] = ws > 0 ? tot / ws : 0; D[i] = det; ok[++m] = i
  }
  for (a1 = 2; a1 <= m; a1++) {
    t = ok[a1]
    for (b = a1 - 1; b >= 1; b--) {
      o = ok[b]
      if (S[o] > S[t] || (S[o] == S[t] && (v(o, "guests", 0) < v(t, "guests", 0) ||
          (v(o, "guests", 0) == v(t, "guests", 0) && N[o, "name"] <= N[t, "name"])))) break
      ok[b + 1] = o
    }
    ok[b + 1] = t
  }
  if (m > 0) print "CHOICE", N[ok[1], "name"]
  else print "NONE no node fits " R["name"] " (" R["mem"] " MB, " R["vcpus"] " vCPU)"
  for (k = 1; k <= m; k++) printf "RANK %s %.1f%s\n", N[ok[k], "name"], S[ok[k]], D[ok[k]]
  for (k = 1; k <= nskip; k++) print "SKIP", skip[k]
  exit (m > 0 ? 0 : 2)
}'
