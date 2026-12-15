import sys, pcbnew as pn
b = pn.LoadBoard(sys.argv[1]); b.BuildConnectivity(); pn.ZONE_FILLER(b).Fill(b.Zones()); pn.SaveBoard(sys.argv[1], b); print("filled")
