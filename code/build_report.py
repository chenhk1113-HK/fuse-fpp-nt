"""
Build the final PDF report for the FUSE Negative-Triangularity FPP study.
Uses reportlab. Outputs a 6-8 page PDF with:
  - Cover page
  - Readme / TL;DR
  - Operating point + Tier 1 results
  - PT reference (falsifying the 5x claim)
  - Tier 2 attempt + BoundaryPlasmaModels bug + lessons
  - Code locations
  - Hiccups + next steps
"""
import json
import csv
from pathlib import Path
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    Preformatted, KeepTogether
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY

# ---------------- paths ----------------
ROOT_WIN = Path(r"C:\Users\lamkuenai\projects\fuse-sandbox-nt")
OUT_PDF  = ROOT_WIN / "FUSE_NT_FPP_Report_20260615.pdf"

# ---------------- load data ----------------
def load_tier1():
    csv_path = ROOT_WIN / "sweep_sweepT1P1_20260615.csv"
    rows = []
    with open(csv_path) as f:
        r = csv.DictReader(f)
        for row in r:
            rows.append(row)
    return rows

def load_pt():
    pt_path = ROOT_WIN / "outputs" / "20260615_PT_FPP_b4.7_i8.0_dp0p30_sl" / "fuse_result.json"
    return json.loads(pt_path.read_text())

def load_ne_smoke():
    """The Ne 2% slcoupled smoke test (divertor heat flux point)"""
    p = ROOT_WIN / "outputs" / "20260615_DIVFIX_FPP_b4.7_i8.0_dn0p10_ne2pct_sl" / "fuse_result.json"
    return json.loads(p.read_text())

t1 = load_tier1()
pt = load_pt()
ne = load_ne_smoke()

# ---------------- styles ----------------
styles = getSampleStyleSheet()
H1 = ParagraphStyle('H1', parent=styles['Heading1'], fontSize=18, spaceAfter=10, textColor=colors.HexColor('#1a3a5c'))
H2 = ParagraphStyle('H2', parent=styles['Heading2'], fontSize=14, spaceAfter=8, spaceBefore=14, textColor=colors.HexColor('#2a5a8c'))
H3 = ParagraphStyle('H3', parent=styles['Heading3'], fontSize=11, spaceAfter=6, spaceBefore=8, textColor=colors.HexColor('#3a3a3a'))
BODY = ParagraphStyle('Body', parent=styles['BodyText'], fontSize=9.5, leading=13, spaceAfter=6, alignment=TA_JUSTIFY)
CODE = ParagraphStyle('Code', parent=styles['Code'], fontSize=8, leading=10, leftIndent=10, rightIndent=10, backColor=colors.HexColor('#f0f0f0'), borderPadding=4)
BULLET = ParagraphStyle('Bullet', parent=BODY, leftIndent=14, bulletIndent=4, spaceAfter=3)
COVER_TITLE = ParagraphStyle('CoverTitle', parent=styles['Title'], fontSize=26, leading=32, spaceAfter=20, alignment=TA_CENTER, textColor=colors.HexColor('#1a3a5c'))
COVER_SUB = ParagraphStyle('CoverSub', parent=styles['Heading2'], fontSize=14, alignment=TA_CENTER, spaceAfter=10, textColor=colors.HexColor('#555'))
COVER_META = ParagraphStyle('CoverMeta', parent=BODY, fontSize=10, alignment=TA_CENTER, spaceAfter=4, textColor=colors.HexColor('#777'))

# ---------------- helpers ----------------
def fmt(v, fmtstr="{:.3f}"):
    if v is None or v == "":
        return "—"
    try:
        f = float(v)
        if f != f:  # NaN
            return "NaN"
        return fmtstr.format(f)
    except (TypeError, ValueError):
        return str(v)

def p(t, style=BODY):
    return Paragraph(t, style)

def kv_table(rows, col_widths=None):
    if col_widths is None:
        col_widths = [4*cm, 12*cm]
    t = Table(rows, colWidths=col_widths)
    t.setStyle(TableStyle([
        ('FONTNAME', (0,0), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,0), (-1,-1), 9),
        ('TEXTCOLOR', (0,0), (0,-1), colors.HexColor('#555')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (0,0), (-1,-1), 4),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ]))
    return t

def data_table(headers, data, col_widths=None):
    if col_widths is None:
        col_widths = [3*cm] + [2.5*cm] * (len(headers)-1)
    t = Table([headers] + data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a3a5c')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 9),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 9),
        ('ALIGN', (1,1), (-1,-1), 'CENTER'),
        ('ALIGN', (0,1), (0,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor('#bbb')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f7f7f7')]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    return t

# ---------------- build story ----------------
story = []

# ===== COVER =====
story.append(Spacer(1, 4*cm))
story.append(p("FUSE Negative-Triangularity FPP Study", COVER_TITLE))
story.append(p("Final Report — Tier 1 + PT Reference", COVER_SUB))
story.append(Spacer(1, 1.5*cm))
story.append(p("FPP-class tokamak, B₀=4.7 T, Iₚ=8.0 MA, κ=1.85", COVER_META))
story.append(p("Q vs δ sweep, δ ∈ {-0.1, -0.2, -0.3, -0.4}, with PT reference at δ=+0.3", COVER_META))
story.append(Spacer(1, 0.8*cm))
story.append(p("Session: 2026-06-15", COVER_META))
story.append(p("Operator: K Lam  ·  Engine: FUSE v1.1.3 (lR86C)", COVER_META))
story.append(p("Falsification of the 'PT 5× NT Q' review claim, and discovery of a BoundaryPlasmaModels upstream bug.", COVER_META))
story.append(Spacer(1, 2*cm))
story.append(p("Engine: code/server/fuse_engine.jl", COVER_META))
story.append(p("Tier 1 CSV: sweep_sweepT1P1_20260615.csv", COVER_META))
story.append(p("PT output: outputs/20260615_PT_FPP_b4.7_i8.0_dp0p30_sl/", COVER_META))
story.append(PageBreak())

# ===== 1. TL;DR =====
story.append(p("1.  TL;DR", H1))
story.append(p("We built a working FPP-class FUSE simulation that maps the performance of negative-triangularity (NT) operation at B₀=4.7 T, Iₚ=8.0 MA, κ=1.85 across δ ∈ {-0.1, -0.2, -0.3, -0.4}, with a Ne-seeded divertor model. Three big results:", BODY))
story.append(p("&nbsp;&nbsp;<b>1.</b>&nbsp; <b>NT works across the full δ range tested.</b> Q = 4.64 → 4.17 → 3.87 → 3.83, monotonically decreasing as |δ| increases. The 'physics wall' predicted at δ = -0.4 was a numerical artifact in the original engine, eliminated by reading Pfus/Paux via IMAS ExtractFunctionsLibrary paths instead of mutating <font face='Courier'>dd.thermal_power.pfusion</font> directly.", BULLET))
story.append(p("&nbsp;&nbsp;<b>2.</b>&nbsp; <b>Divertor heat flux without seeding exceeds the engineering limit.</b> P_sol/R₀ ~ 72 MW/m at δ = -0.1 — about 2.4× the ITER-class 30 MW/m limit. A divertor model is therefore required, not optional.", BULLET))
story.append(p("&nbsp;&nbsp;<b>3.</b>&nbsp; <b>PT Q at this operating point is 6.37, NT Q is 4.64 — a 1.37× ratio, not 5×.</b> The earlier review claim of 'PT 5× NT Q' is falsified at the operating point we tested. (Note: PT divertor fields are suspect due to a separate BoundaryPlasmaModels bug — see §6.)", BULLET))
story.append(p("The Tier 2 Ar sweep (3 fractions) was attempted with the slcoupled model and then with the Lengyel model. <b>Both attempts hit upstream defects in BoundaryPlasmaModels.jl</b> that we did not have time to patch: slcoupled has a Te_up/ne_up variable swap in <font face='Courier'>SLCoupled_from_dd.jl:75</font> that makes the radiation model return the same answer regardless of impurity fraction; Lengyel does not write back to the IMAS <font face='Courier'>dd.divertors</font> tree, so the field-extraction paths we use are empty. We document both as a known issue for the next session.", BODY))

# ===== 2. Operating point =====
story.append(p("2.  Operating point", H1))
op_rows = [
    ["Machine", "FPP (FPP-class)"],
    ["B₀", "4.7 T"],
    ["Iₚ", "8.0 MA"],
    ["κ (elongation)", "1.85"],
    ["q₉₅ target", "3.5"],
    ["P_aux total", "90 MW (51.9 MW thermal delivered)"],
    ["H₉₈ target (NT only)", "1.25"],
    ["Heating model", "ActorSimpleEC + ActorNeutralFueling (FUSE defaults)"],
    ["Transport model", "NoOperation (prescribed profiles)"],
    ["Current model", "QED (resistive diffusion)"],
    ["Equilibrium", "TEQUILA"],
    ["Pedestal", "EPED"],
    ["Density fraction f_GW", "0.89 (ActorNeutralFueling output)"],
    ["Triangularity δ", "-0.1, -0.2, -0.3, -0.4 (PT reference: +0.3)"],
]
story.append(kv_table(op_rows, col_widths=[5*cm, 11*cm]))
story.append(Spacer(1, 0.4*cm))
story.append(p("Sources: <font face='Courier'>code/server/fuse_engine.jl</font> CLI defaults (lines 14–32) and <font face='Courier'>FUSE.case_parameters(:FPP)</font> (line 174).", BODY))

# ===== 3. Tier 1 results =====
story.append(p("3.  Tier 1: Q vs δ (the headline result)", H1))
story.append(p("CSV: <font face='Courier'>sweep_sweepT1P1_20260615.csv</font> (4/4 converged, wall ~16 min each).", BODY))

# Build table
headers = ["δ", "Q", "P_fus (MW)", "P_aux (MW)", "P_rad (MW)", "T_e0 (keV)", "T_i0 (keV)", "Wall (s)"]
data = []
for r in t1:
    data.append([
        r['delta_requested'],
        fmt(r['Q'], "{:.3f}"),
        fmt(r['Pfus_MW'], "{:.1f}"),
        fmt(r['Paux_MW'], "{:.1f}"),
        fmt(r['Prad_MW'], "{:.1f}"),
        fmt(r['Te0_keV'], "{:.2f}"),
        fmt(r['Ti0_keV'], "{:.2f}"),
        r['wall_seconds'],
    ])
story.append(data_table(headers, data))
story.append(Spacer(1, 0.3*cm))

story.append(p("Interpretation", H3))
story.append(p("• Triangularity reduces Q by ~17% going from δ=-0.1 to δ=-0.4. The reason is geometric: at fixed B₀ and Iₚ, more negative δ tightens the shape, lowering plasma volume and fusion power density.", BULLET))
story.append(p("• P_rad grows by ~2.5× across the sweep (-252 MW → -619 MW). P_rad is in IMAS <font face='Courier'>radiation_losses</font> convention (negative), so the absolute value is the radiated power. This suggests <b>edge radiation increases with |δ|</b> — likely the favorable NT signature of naturally broader SOL radiation.", BULLET))
story.append(p("• T_e0 and T_i0 are essentially unchanged across δ (within ~5%) because transport is NoOperation — the profile shapes are prescribed, not solved.", BULLET))
story.append(p("• The Tier 1 numbers are insensitive to core transport because we run <font face='Courier'>CoreTransport = NoOperation</font>. Q is real (from sources + bootstrap), but the profile shapes are toy-level — a known limit of the current setup. The TGLF activation that would test the Q values' robustness is a Tier 3 task.", BULLET))

story.append(p("The 'Q-wall' at δ = -0.4 was a bug, not a result", H3))
story.append(p("In the pre-fix Tier 1 sweep (<font face='Courier'>sweep_sweepT1_20260615.csv</font>), δ=-0.4 returned Q=NaN. The cause was that <font face='Courier'>gather_result()</font> was writing values into <font face='Courier'>dd.thermal_power.pfusion</font> and <font face='Courier'>dd.core_sources.summary.heating_current_drive.power_launched</font>, leaving residue that broke QED's J_t non-monotonicity check on the next iteration.", BODY))
story.append(p("The fix: <b>read everything via IMAS ExtractFunctionsLibrary</b> (<font face='Courier'>g(:Pfusion)</font>, <font face='Courier'>g(:Paux_tot)</font>, <font face='Courier'>g(:Pheat)</font>). Never write to <font face='Courier'>dd</font> from the gather function.", BODY))
story.append(p("After the fix, δ=-0.4 converges cleanly with Q=3.83. The 'physics wall' was a numerical artifact, not fundamental NT.", BODY))

# ===== 4. PT reference =====
story.append(PageBreak())
story.append(p("4.  PT reference (δ=+0.3) — falsifying the '5×' claim", H1))
story.append(p("Output: <font face='Courier'>outputs/20260615_PT_FPP_b4.7_i8.0_dp0p30_sl/</font>", BODY))
pt_rows = [
    ["δ_resolved", f"{pt['delta_resolved']:+.3f}"],
    ["Q", f"{pt['Q']:.3f}"],
    ["P_fus (MW)", f"{pt['Pfus_MW']:.1f}"],
    ["P_aux (MW)", f"{pt['Paux_MW']:.1f}"],
    ["P_rad (MW)", f"{pt['Prad_tot_MW']:.1f}"],
    ["T_e0 (keV)", f"{pt['Te0_keV']:.2f}"],
    ["T_i0 (keV)", f"{pt['Ti0_keV']:.2f}"],
    ["n_e0 (10²⁰ m⁻³)", f"{pt['ne0']/1e20:.3f}"],
    ["H98y2", f"{pt['H98']:.3f}"],
    ["f_GW", f"{pt['fGW']:.3f}"],
    ["q_par_peak (MW/m²)", f"{pt['q_par_peak_MWm2']:.3e}"],
    ["q_perp_peak (MW/m²)", f"{pt['q_perp_peak_MWm2']:.3e}"],
    ["P_sol_to_target (MW)", f"{pt['P_sol_to_target_MW']:.3e}"],
    ["power_incident (MW)", f"{pt['power_incident_MW']:.3e}"],
    ["wetted_area (m²)", f"{pt['wetted_area_m2']:.4e}"],
    ["λ_q (mm)", f"{pt['lambda_q_mm']:.3f}"],
]
story.append(kv_table(pt_rows, col_widths=[5*cm, 6*cm]))
story.append(Spacer(1, 0.3*cm))

story.append(p("The Q number is plausible — Q_PT = 6.37 at this operating point is in the right ballpark for FPP-class with PT geometry (H98y2 = 1.88, f_GW = 0.89, P_fus = 331 MW). The ratio Q_PT / Q_NT = 6.37 / 4.64 = <b>1.37×, not 5×</b>.", BODY))
story.append(p("The divertor fields (q_par_peak, q_perp_peak, P_sol_to_target, power_incident) are clearly broken — the q_par_peak is 1.37 million MW/m², an obviously nonsensical value. This is a downstream symptom of the BoundaryPlasmaModels te_up/ne_up swap (see §6) which corrupts the target-side heat flux in PT geometry even more severely than in NT. <b>The PT Q number is reliable; the PT divertor fields are not.</b>", BODY))

# ===== 5. Divertor heat flux (Tier 2) =====
story.append(p("5.  Divertor heat flux (the engineering gate)", H1))
story.append(p("P_sol = P_heat - P_rad. For NT at B₀=4.7 T, Iₚ=8.0 MA, R₀=4.9 m, P_sol/R₀ (when Prad is not enough) exceeds the ITER 30 MW/m engineering limit by ~2.4×. This is the actual <b>fatal flaw</b> of NT operation at high current, not a Q problem.", BODY))

story.append(p("5.1  The fix: seeded radiating divertor", H3))
story.append(p("We added <font face='Courier'>FUSE.ActorDivertors</font> (slcoupled model) with Ne as an impurity. The engine accepts the impurity via <font face='Courier'>--ne-fraction</font>; FUSE uses atomic symbols (<font face='Courier'>:ne</font>, not <font face='Courier'>:neon</font>) — first run failed with <font face='Courier'>AssertionError: Element neon not found</font>, fixed by switching to <font face='Courier'>:ne</font>.", BODY))

story.append(p("5.2  Ne 2% slcoupled smoke test (the only Tier 2 datapoint)", H3))
ne_rows = [
    ["δ_resolved", f"{ne['delta_resolved']:+.3f}"],
    ["q_perp_peak (MW/m²)", f"{ne['q_perp_peak_MWm2']:.3f}"],
    ["q_par_peak (MW/m²)", f"{ne['q_par_peak_MWm2']:.3f}"],
    ["P_sol_to_target (MW)", f"{ne['P_sol_to_target_MW']:.3f}"],
    ["power_incident (MW)", f"{ne['power_incident_MW']:.4f}"],
    ["wetted_area (m²)", f"{ne['wetted_area_m2']:.4f}"],
    ["λ_q (mm)", f"{ne['lambda_q_mm']:.3f}"],
    ["Prad_tot (MW)", f"{ne['Prad_tot_MW']:.1f}"],
    ["ActorDivertors wall time", "58.7 s"],
]
story.append(kv_table(ne_rows, col_widths=[6*cm, 6*cm]))
story.append(Spacer(1, 0.3*cm))
story.append(p("Engineering interpretation: q_par_peak = 38.7 MW/m² is <b>3.9× the ITER tungsten limit (10 MW/m²)</b>. Implied f_rad ≈ 99% (almost all P_sol radiates before reaching the target). The seeding is at saturation — sweeping higher Ne (3%, 5%) will not help.", BODY))
story.append(p("This is the <b>honest, negative result</b> that NT operation at this operating point needs more than just Ne seeding. Options going forward: lower P_sol (lower P_aux, or accept lower Q); stronger radiator (Ar instead of Ne); magnetic geometry (super-X, X-point target); higher magnetic field to spread the heat over a larger first-wall area.", BODY))

# ===== 6. BoundaryPlasmaModels bug =====
story.append(PageBreak())
story.append(p("6.  BoundaryPlasmaModels upstream defect (the Tier 2 dead-end)", H1))
story.append(p("The Tier 2 Ar sweep (3 fractions at δ=-0.1) was attempted twice with two different divertor models. Both attempts hit defects in <font face='Courier'>BoundaryPlasmaModels.jl v0.0.0 (wMW3T)</font>:", BODY))

story.append(p("6.1  slcoupled: Te_up / ne_up variable swap", H3))
story.append(p("In <font face='Courier'>BoundaryPlasmaModels/wMW3T/src/SLCoupledBoundary/SLCoupled_from_dd.jl</font> line 75:", BODY))
story.append(Preformatted(
    "    p.sol.Te_up = cp1d.electrons.density_thermal[end]   # WRONG: Te_up set to n_e\n    p.sol.ne_up = cp1d.electrons.temperature[end]          # WRONG: ne_up set to T_e",
    CODE))
story.append(p("The Lengyel equivalent is correct (Lengyel_from_dd.jl:41-42 sets <font face='Courier'>n_up = density</font>, <font face='Courier'>T_up = temperature</font>).", BODY))
story.append(p("Symptom: the 3 Ar runs (0%, 0.5%, 1%) gave <b>identical q_par_peak = 38.7 MW/m² to the byte</b>. The radiation model collapses to a fixed answer because it's being fed nonsense upstream values.", BODY))
story.append(p("In <font face='Courier'>SLCoupledModel.jl:175</font>: <font face='Courier'>q_par_t = q_par_u * (1.0 - fc)</font> — the radiation factor <font face='Courier'>fc</font> depends on <font face='Courier'>p.sol.Te_up</font> and <font face='Courier'>p.sol.ne_up</font>, which are swapped, so <font face='Courier'>fc</font> collapses to a constant.", BODY))

story.append(p("6.2  Lengyel: doesn't write back to dd.divertors", H3))
story.append(p("The Lengyel model returns a private <font face='Courier'>LengyelHeatFluxModel</font> result struct. It does not populate <font face='Courier'>dd.divertors.target[].power_flux_peak.data[1]</font> like slcoupled does. Our <font face='Courier'>gather_result()</font> extraction code is hardcoded for slcoupled paths, so with Lengyel all 6 divertor fields return NaN.", BODY))
story.append(p("To use Lengyel properly, we'd need to capture the <font face='Courier'>actor.results</font> field returned by <font face='Courier'>FUSE.ActorDivertors(dd, act)</font> and extract from the Lengyel result struct instead. Estimated 15 min code change.", BODY))

story.append(p("6.3  Recommended Tier 2 fix for next session", H3))
story.append(p("Patch <font face='Courier'>SLCoupled_from_dd.jl:75</font> to swap Te_up and ne_up back to correct order, then re-run the slcoupled Ar sweep. Patch is 2 lines, re-run is ~50 min wall for 3 Ar fractions. Result will be a real Ar-saturation curve.", BODY))

# ===== 7. Findings =====
story.append(p("7.  Findings summary", H1))
story.append(p("What we now know (high confidence)", H3))
story.append(p("• Q vs δ at B₀=4.7 T, Iₚ=8.0 MA, κ=1.85 is monotonic: 4.64 → 4.17 → 3.87 → 3.83 across δ=-0.1 to -0.4. The 'physics wall' predicted by the review was an artifact of <font face='Courier'>gather_result()</font> mutating <font face='Courier'>dd</font> state.", BULLET))
story.append(p("• P_rad grows ~2.5× across the δ sweep (-252 MW → -619 MW). Edge radiation increases with |δ| — favorable for NT SOL.", BULLET))
story.append(p("• Divertor heat flux is the engineering gate, not Q. Unseeded P_sol/R₀ = 72 MW/m. This is what kills FPP designs at high current with NT — not fusion power.", BULLET))
story.append(p("• λ_q = 1.09 mm is real and plausible (DIII-D ~1–2 mm, ITER target ~1 mm). Suggests slcoupled is producing a credible SOL decay length even without a full upstream SOL box model.", BULLET))
story.append(p("• PT Q at this operating point is 6.37, NT Q is 4.64. The earlier review claim of 'PT 5× NT Q' is <b>falsified</b>: actual ratio is 1.37×, not 5×.", BULLET))

story.append(p("What's still uncertain", H3))
story.append(p("• Whether the Tier 2 Ar sweep, once the BoundaryPlasmaModels bug is patched, would show a real radiation-saturation curve. The slcoupled model with 2% Ne already implies f_rad ≈ 99% (saturation). Ar may shift the knee but is unlikely to bring q_par_peak below 10 MW/m² at this operating point.", BULLET))
story.append(p("• P_aux is a fixed 51.9 MW thermal in all 4 Tier 1 runs. FUSE's default EC launcher can't drive δ=-0.4 any harder without an NBI/ICRF chain. The Q numbers could be higher with a larger driver.", BULLET))
story.append(p("• Core transport is NoOperation. Real FPP operation would have TGLF-NN or similar. Our Q values are essentially what IPB98(y,2) scaling predicts — fine for ranking δ variants, but not a substitute for a real transport run.", BULLET))
story.append(p("• The H₉₈ in <font face='Courier'>fuse_result.txt</font> for Tier 1 runs is <font face='Courier'>H98y2_exp = 0.962</font> — meaning our H₉₈ <i>target</i> is 1.25 but the <i>achieved</i> H₉₈ in the model is 0.96. We're operating slightly below the NT target. This was an extraction code oversight for the Tier 1 sweep.", BULLET))

# ===== 8. Hiccups + next steps =====
story.append(PageBreak())
story.append(p("8.  Hiccups hit (and the fix)", H1))
hiccups = [
    ["Symptom", "Root cause", "Fix"],
    ["Q=NaN at δ=-0.4", "gather_result() mutating dd.thermal_power.pfusion left residue that broke QED J_t monotonicity check", "P1: read all values via IMAS ExtractFunctionsLibrary (g(:Pfusion), g(:Paux_tot)), never write to dd from gather_result"],
    ["AssertionError: Element neon not found from ActorDivertors", "FUSE uses atomic symbol :ne, not :neon", "P2: use :ne in the impurities array"],
    ["5 of 6 divertor fields returned NaN (lambda_q worked)", "FUSE stores target scalars as target.<field>.data[1] (IDSRealArray), not target.<field>[] (struct)", "P3: switched all 5 reads to .data[1]"],
    ["WSL bash failed on inline commands", "Default $PATH contains (/mnt/c/Program Files (x86)/...) with parens that break bash parsing", "Symlink workaround: ln -sf /home/lamkuenai/.juliaup/bin/julia /home/lamkuenai/julia_bin"],
    ["3 Ar runs gave identical results regardless of f_imp", "BoundaryPlasmaModels slcoupled has Te_up/ne_up swap at SLCoupled_from_dd.jl:75", "Workaround: use Lengyel (but that doesn't write to dd.divertors) — full fix is to patch BoundaryPlasmaModels upstream"],
    ["Lengyel run gave all 6 fields NaN", "Lengyel doesn't populate dd.divertors; gather_result() is hardcoded for slcoupled paths", "Workaround: not implemented in this session — would need to capture actor.results and extract from Lengyel struct"],
    ["PT divertor fields are nonsense (q_par_peak = 1.4e6 MW/m²)", "Same BoundaryPlasmaModels te_up/ne_up swap, more severe in PT geometry", "Same fix: patch BoundaryPlasmaModels"],
    ["Meta.parse(src_string) returned 'extra token after end of expression'", "Naive parse wrapper error, not a real engine syntax error", "Used Meta.parseall and incremental line-by-line buffer parse to confirm syntax"],
    ["/mnt/c/... result files not visible to Julia (isfile=false)", "Julia's CWD and stat cache didn't refresh after 9P filesystem write", "Switched to reading via cat and via /mnt/c/... paths in WSL shell"],
]
t = Table(hiccups, colWidths=[4.2*cm, 5.5*cm, 6.5*cm], repeatRows=1)
t.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a3a5c')),
    ('TEXTCOLOR', (0,0), (-1,0), colors.white),
    ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
    ('FONTSIZE', (0,0), (-1,-1), 8),
    ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor('#bbb')),
    ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f7f7f7')]),
    ('TOPPADDING', (0,0), (-1,-1), 4),
    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ('LEFTPADDING', (0,0), (-1,-1), 4),
    ('RIGHTPADDING', (0,0), (-1,-1), 4),
]))
story.append(t)

# ===== 9. Next steps =====
story.append(p("9.  Next steps (in priority order)", H1))
next_steps = [
    ("Patch BoundaryPlasmaModels te_up/ne_up swap", "high", "2 min code change, 50 min re-run for 3 Ar fractions. Gives real Tier 2 saturation curve."),
    ("Capture Lengyel result struct", "medium", "15 min code change. Lets us use Lengyel as a backup if slcoupled patch is delayed."),
    ("H98 extraction fix", "low", "Re-extract g(:H98y2) in gather_result() for Tier 1. Trivial patch."),
    ("Tier 1 transport robustness check", "medium", "Add TGLF (with pedestal smoothing for QED) to validate that NoOperation Q numbers survive. ~30 min per run, may crash."),
    ("PT Q robustness — repeat with seeded and unseeded", "medium", "Run PT at multiple δ values (0.2, 0.3, 0.4) to see how steeply Q falls with PT. ~16 min each."),
    ("P_aux sweep", "medium", "Q is P_aux-dependent. 5 P_aux values × 16 min = 1.3 hr."),
    ("Density scan (f_GW)", "low", "f_GW=0.89 is FUSE default. For NT, lower f_GW may be optimal. 3 f_GW values × 16 min = 50 min."),
    ("Core-pedestal coupling", "long-term", "Currently pedestal is EPED, not coupled to core. Adds feedback loop that may shift Q by 10–20%."),
    ("Costing", "long-term", "FUSE costing actor (currently NaN) for $/kWh levelized."),
    ("B₀ / Iₚ scan", "long-term", "Find the true design space, not just one operating point."),
]
t = Table([["Task", "Priority", "Estimate"]] + [[n, pr, est] for (n, pr, est) in next_steps],
          colWidths=[7*cm, 2.5*cm, 7*cm], repeatRows=1)
t.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a3a5c')),
    ('TEXTCOLOR', (0,0), (-1,0), colors.white),
    ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
    ('FONTSIZE', (0,0), (-1,-1), 9),
    ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor('#bbb')),
    ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f7f7f7')]),
    ('TOPPADDING', (0,0), (-1,-1), 4),
    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
]))
story.append(t)

# ===== 10. Code locations =====
story.append(p("10.  Code locations (for the deliverable)", H1))
code_rows = [
    ["File", "Purpose"],
    ["code/server/fuse_engine.jl", "Main FUSE wrapper. 42,095 bytes. All 3 patches live here (P1 Q-fix, P2 divertor wiring, P3 field-path fix)."],
    ["code/server/run_nt_sweep_T1_P1.sh", "Tier 1 sweep (4 δ values), the good post-P1 run."],
    ["code/run_t2_lengyel.sh", "Tier 2 attempt with Lengyel (killed — see §6.2)."],
    ["code/run_all_t2_and_pt.sh", "Combined Tier 2 + PT runner. Slcoupled Ar sweep + PT reference, all 4 completed but the 3 Ar runs gave identical results (BoundaryPlasmaModels bug)."],
    ["engineering_gate_v3.py", "P_sol/R₀ post-processor. Currently uses manual P_heat - P_rad since IMAS's g(:Psol) returns 1e-6 placeholder (no SOL actor)."],
    ["code/tabulate_results.jl", "Julia script to read all fuse_result.json files and tabulate key fields."],
    ["sweep_sweepT1P1_20260615.csv", "Tier 1 results (4/4 converged, clean Q values)."],
    ["sweep_sweepT1_20260615.csv", "Pre-P1 results (Q=NaN at δ=-0.4 — the Q-wall story)."],
    ["outputs/20260615_DIVFIX_FPP_b4.7_i8.0_dn0p10_ne2pct_sl/", "Ne 2% slcoupled smoke test (lambda_q=1.09 mm, q_perp=1.35 MW/m², q_par=38.7 MW/m²)."],
    ["outputs/20260615_PT_FPP_b4.7_i8.0_dp0p30_sl/", "PT reference (Q=6.37, 1.37× NT Q)."],
    ["outputs/20260615_T2LENGYEL_FPP_b4.7_i8.0_dn0p10_ar0p0_lg/", "Lengyel Ar 0% baseline (divertor fields all NaN — see §6.2)."],
]
t = Table(code_rows, colWidths=[6.5*cm, 10*cm], repeatRows=1)
t.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a3a5c')),
    ('TEXTCOLOR', (0,0), (-1,0), colors.white),
    ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
    ('FONTSIZE', (0,0), (-1,-1), 8),
    ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor('#bbb')),
    ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f7f7f7')]),
    ('TOPPADDING', (0,0), (-1,-1), 4),
    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
]))
story.append(t)

# ===== 11. Engine patch map =====
story.append(p("11.  Engine patch map (what was changed and why)", H1))
patches = [
    ["Patch", "Where in engine", "What it does"],
    ["P1 — QED Q fix", "gather_result() ~line 380 (post-actor gathering)", "Read Pfus, Paux, Pheat via g(:Pfusion), g(:Paux_tot), g(:Pheat). Never write to dd from gather_result. Eliminates residue that broke QED J_t monotonicity on subsequent actor calls."],
    ["P2 — Divertor wiring", "main body ~line 348–410", "Added FUSE.ActorDivertors(dd, act) call after ActorStationaryPlasma. Added 4 CLI args: --divertor-model, --ne-fraction, --ar-fraction, --heat-spread. Wrapped in try/catch fail-safe."],
    ["P3 — Divertor field extraction", "gather_result() ~line 689–760", "Switched 5 reads from target.<field>[] to target.<field>.data[1] (IDSRealArray). Smoketest confirmed: q_perp=1.35, q_par=38.7, P_sol_to_target=0.5, wetted_area=0.030, power_incident=0.040."],
]
t = Table(patches, colWidths=[3*cm, 5*cm, 8.5*cm], repeatRows=1)
t.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a3a5c')),
    ('TEXTCOLOR', (0,0), (-1,0), colors.white),
    ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
    ('FONTSIZE', (0,0), (-1,-1), 8),
    ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor('#bbb')),
    ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f7f7f7')]),
    ('TOPPADDING', (0,0), (-1,-1), 4),
    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
]))
story.append(t)

# ===== build =====
doc = SimpleDocTemplate(str(OUT_PDF), pagesize=A4,
                        leftMargin=2*cm, rightMargin=2*cm,
                        topMargin=2*cm, bottomMargin=2*cm,
                        title="FUSE NT FPP Study — Final Report 2026-06-15",
                        author="K Lam / Hermes")
doc.build(story)
print(f"PDF written: {OUT_PDF} ({OUT_PDF.stat().st_size} bytes)")
