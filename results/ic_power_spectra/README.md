# Initial-condition power spectra

`L50_N128_swift.pk` and `L50_N512_swift.pk` are cosmokit measurements of the SWIFT-format initial conditions (z=99): CIC assignment, deconvolved, mesh equal to the particle grid. Columns are k [1/Mpc], P(k) [Mpc^3] and the number of modes.

Both were made with the shot-noise subtraction on (`shot_subtracted 1` in the header). The initial conditions use a lattice particle load, which has no shot noise, so the subtraction pushes most bins below zero. To recover the unsubtracted spectrum add V/N back, where V is the box volume (74.0631 Mpc)^3 and N the particle number: 0.194 Mpc^3 for 128^3 particles and 0.00303 Mpc^3 for 512^3. The result matches linear theory from CAMB at z=99. See `analysis/exploratory/pk.py`.
