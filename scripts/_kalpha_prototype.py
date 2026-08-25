"""Prototype: FPP-NT k_alpha under Bohm/gyro-Bohm vs dipole demonstration."""
import math

T_i0_keV = 17.804
B0_T = 4.700
a_m = 1.582
R0_m = 4.900
tau_e_efl = 1.426
tau_e_imas_h98 = 1.360
tau_e_manual = 1.201

keV_to_J = 1.602176634e-16
T_i_J = T_i0_keV * keV_to_J

m_D_kg = 3.3435837e-27
m_T_kg = 5.0073563e-27
m_i_kg = 0.5 * (m_D_kg + m_T_kg)

e_charge = 1.602176634e-19
Omega_i = e_charge * B0_T / m_i_kg

rho_i = math.sqrt(2 * m_i_kg * T_i_J) / (e_charge * B0_T)
rho_star = rho_i / a_m

print(f"FPP-baseline (B0=4.7T, Ip=8MA, T_i0=17.8 keV, a=1.582m)")
print(f"  m_i           = {m_i_kg*1e27:.3f} amu (D-T mix)")
print(f"  Omega_i       = {Omega_i:.3e} rad/s")
print(f"  rho_i         = {rho_i*1e3:.3f} mm")
print(f"  rho*          = {rho_star:.4e}")
print()

print("tau_e trio (s):  EFL = {:.3f},  IMAS_h98 = {:.3f},  manual = {:.3f}".format(
    tau_e_efl, tau_e_imas_h98, tau_e_manual))
print()
print("k_alpha BOHM (alpha=2)      = tau_e x Omega_i x rho*^2")
print("k_alpha GYRO-BOHM (alpha=3) = tau_e x Omega_i x rho*^3")
print()
print(f"{'tau_e source':15s}  {'tau_e (s)':>10s}  {'k_alpha,2':>14s}  {'k_alpha,3':>14s}")
for label, tau in [('EFL', tau_e_efl), ('IMAS_H98', tau_e_imas_h98), ('manual', tau_e_manual)]:
    k2 = tau * Omega_i * rho_star**2
    k3 = tau * Omega_i * rho_star**3
    print(f"{label:15s}  {tau:>10.3f}  {k2:>14.3e}  {k3:>14.3e}")

print()
print("Dipole-demonstration anchor (Bohm estimate, demo device):")
B_demo = 1.0
a_demo = 0.5
T_i_demo_keV = 5.0
rho_i_demo = math.sqrt(2 * m_i_kg * T_i_demo_keV * keV_to_J) / (e_charge * B_demo)
rho_star_demo = rho_i_demo / a_demo
Omega_demo = e_charge * B_demo / m_i_kg
print(f"  B_demo    = {B_demo} T,  a_demo = {a_demo} m,  T_i_demo = {T_i_demo_keV} keV")
print(f"  rho_i_demo  = {rho_i_demo*1e3:.3f} mm,  rho*_demo = {rho_star_demo:.4e}")
print(f"  Omega_demo  = {Omega_demo:.3e} rad/s")
for tau in (0.5, 1.0, 2.0):
    k_α_2 = tau * Omega_demo * rho_star_demo**2
    print(f"  tau_e_demo={tau} s  ->  k_alpha,2 = {k_α_2:.3e}")
