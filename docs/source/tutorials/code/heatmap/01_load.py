from pypana.readers import SmartReader

FILE_PATH = "../../ExampleFiles/TSISMSPS/20240620_CoatingHexadecanol_N_dWdlogDp_Row.TXT"
data = SmartReader(FILE_PATH).read()

print(len(data))  # 27, number of loaded measurements
