from pypana.readers import SmartReader

FILE_PATH = "../../ExampleFiles/20250822_PALAS_WELAS.txt"
data = SmartReader(FILE_PATH).read()

print(len(data))  # 14 measurements -> 7 (upstream, downstream) pairs
