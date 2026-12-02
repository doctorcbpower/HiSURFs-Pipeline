# Comparison of L50_N128 and L50_N512 at z=4

Both runs use the same box and cosmology and share their large-scale phases: the same haloes form in the same places (median separation 0.05 Mpc/h for the matched centrals), so they can be compared object by object. The monofonIC configuration for L50_N128 is not yet in the repository, so the seed is only confirmed for L50_N512 (12345). Everything here is at output 125 (z=4) unless stated. Scripts are in `analysis/`; the figures are in `results/figures/`. The comparison uses a single realisation of a 50 Mpc/h box, so there are few massive haloes: the highest host-mass bin in the matched sample holds 15 haloes.

## Power spectra

Figure: `results/figures/fig4_power_spectra.png`.

- Both initial-condition spectra agree with linear theory at z=99 once the subtracted shot noise is added back (see `ics/README.md`).
- At z=4 both runs follow linear theory for k below about 0.3 /Mpc and halofit (Mead 2020) to within about 10% beyond that, out to k of about 4 /Mpc for L50_N128 and about 10 /Mpc for L50_N512. The scatter at low k reflects the small number of modes.
- L50_N128 matches L50_N512 to about 1% for k up to 1 /Mpc and falls 3 to 5% below it for k between 2 and 4 /Mpc. Above about 4.5 /Mpc it rises steeply as the mesh Nyquist wavenumber (5.4 /Mpc) is approached, so it should not be used there.

## Mass functions

Figure: `results/figures/fig1_mass_functions.png`.

- The FoF mass functions of the two runs overlap, and follow the hmf fits for FoF haloes to about 10%.
- The largest FoF groups have 3.09e12 M_sun/h (L50_N128) and 2.90e12 M_sun/h (L50_N512). The most massive HBT hosts, summing central and satellites, have 2.94e12 and 2.64e12 M_sun/h.
- The HBT host-total mass function converges. Counts of hosts in L50_N128 against L50_N512 are 216 against 199 between 3e11 and 1e12 M_sun/h, and 32 against 35 between 1e12 and 5e12.
- The mass function of the central's own bound mass does not converge: 190 against 116 between 3e11 and 1e12, and 26 against 20 between 1e12 and 5e12. L50_N128 keeps material in the central that L50_N512 resolves as satellites.

## Resolved haloes through time

At output 120 (z=4.16), the satellites in L50_N512 hold 12 to 29% of the host mass, depending on host mass between 1.5e11 and 3e12 M_sun/h, against 0.5 to 19% in L50_N128. The first resolved central subhalo, with at least 20 bound particles, appears at z of about 18 in L50_N512 and about 10.5 in L50_N128. At z=4 L50_N512 has 172,989 centrals and 33,137 satellites; L50_N128 has 1389 and 126. Figure: `results/exploratory/hbt_N128_vs_N512.png`.

## Matched structural properties

Figures: `results/figures/fig3_matched_properties.png`, `fig3b_ratio_vs_mass.png`. 647 of the 668 L50_N512 centrals above 1.5e11 M_sun/h (host mass) have a counterpart in L50_N128, with a median separation of 0.05 Mpc/h. Median ratios of L50_N128 to L50_N512:

- Central bound mass 1.24, host total mass 1.04, T/|U| of the bound particles 0.94 (scatter 0.04 dex).
- Vmax 1.06 and Vpeak 1.12, with scatter of 0.05 and 0.04 dex.
- Rmax 1.18 (scatter 0.25 dex), half-mass radius 1.26 and specific angular momentum 1.64 (scatter 0.28 dex).

With host mass, the ratios for central bound mass, half-mass radius and angular momentum move towards 1 (central bound mass from 1.27 to 1.12 between 2e11 and 2e12 M_sun/h). The ratio for Vmax stays at 1.05 to 1.06 across the five mass bins, and host total mass stays within 1 to 5% of unity. The larger radius and angular momentum in L50_N128 are consistent with its centrals retaining outskirts and unresolved substructure, but that has not been tested.

## Vmax and Rmax

Figure: `results/figures/fig2_vmax_rmax.png`.

- `Vmax^2 * Rmax / (G * m_p)` is an integer to within 0.01 for essentially every subhalo. Vmax is therefore the circular velocity at the radius of one particle, set by that whole number of enclosed particles. This produces the stripes visible in the plot.
- Fewer than 30 particles are enclosed at Rmax for 62% of the L50_N512 subhaloes and 73% of the L50_N128 ones; fewer than 100 for 92% and 97%. The medians are 24 and 19.
- The L50_N128 relation is nearly flat at about 150 km/s from 10 to 60 kpc, which is the 20-particle floor. The median Rmax of centrals is 26 kpc in L50_N128 and 7.7 kpc in L50_N512, against physical softening lengths of 3.1 and 1.2 kpc. About 7% of matched L50_N128 centrals have Rmax within 1.5 softening lengths.
- Softening makes Vmax smaller, so it cannot account for L50_N128 reading 5 to 6% higher than L50_N512. Candidates not yet tested: unresolved substructure left in the central's bound set, and the small-scale initial power that only the finer grid contains.

## Projections

Figure: `results/figures/fig5_projections.png`. The 20 most massive hosts in each run are circled at the virial radius (Bryan and Norman 1998, Delta_vir = 176 times the critical density at z=4, from the host-total bound mass), which is 273 to 356 comoving kpc/h. Seventeen of the twenty in L50_N128 are also among the twenty in L50_N512.

## Open questions

- Whether the Vmax offset comes from the bound-particle set or from the different small-scale initial power.
- A spherical-overdensity M200 around the matched centres, measured from the particles, would give a halo mass free of substructure effects.
- Whether the 2048^3 run changes the picture: its particle mass is 64 times smaller than L50_N512.
