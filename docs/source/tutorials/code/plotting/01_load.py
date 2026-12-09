from pypana.readers import SmartReader

FILE_PATH = "../../ExampleFiles/TSISMSPS/20240620_CoatingHexadecanol_N_dWdlogDp_Row.TXT"
data = SmartReader(FILE_PATH).read()

ONE_MODE = (8, 9, 11, 12, 13, 14, 16)
TWO_MODES = (5, 6, 7)

for key in ONE_MODE:
    data.measurements[key].fit()

for key in TWO_MODES:
    data.measurements[key].fit(modes=2)

print(len(data))  # 27, number of loaded measurements
