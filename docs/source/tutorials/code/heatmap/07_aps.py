aps = SmartReader("../../ExampleFiles/20230516_TSI_APS3321.TXT").read()

print(len(aps))  # 107, one scan per minute with pauses in between

aps.heatmap(range(len(aps)), "dN/dlogdp")
