# MISUMI FCL AA plain pivot pins

From the 2019 US catalog, printed p.951. Example: `FCLAA-D3-L20-DKC`.

Only AA pins with DKC (h6) are offered; base g6 pins and ends B through H are not modeled. Optional centering holes, identification grooves and unspecified edge breaks are omitted. Nominal D is permitted by h6; its numeric tolerance band, roughness, hardness and finish are not checked.

Only the size rows in `data/sizes.csv` are offered. L takes 0.1 mm steps from 5 to min(200, 20 x D); the availability table also limits D3 to D5 to L100. Other sizes, finer increments and extra options are refused. Ordering prefixes and finishes are in `data/types.csv`. Dimensions are cited in `sources.toml`.

The checker reads catalog CSVs independently of the recipe.
