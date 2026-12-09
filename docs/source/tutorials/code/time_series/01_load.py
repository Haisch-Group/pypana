from pypana.readers import SmartReader

FILE_PATH = "../../ExampleFiles/20230222_TSI_CPC3775.txt"
data = SmartReader(FILE_PATH).read()

print(len(data))  # 17, number of loaded measurements
