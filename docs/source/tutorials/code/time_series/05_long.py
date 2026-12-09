from pypana.plots.base.settings import FigureSize, Legend

room = SmartReader(
    "../../ExampleFiles/TSICPC/20240624_RoomMonitoring_C_Row.21.txt"
).read()

print(len(room))  # 52 measurements of 10 h each, 1.87 million samples

(
    room.time_series(range(len(room)), Quantity.NUMBER)
    + TimeSeriesLine(average=timedelta(minutes=10), colors="#1f77b4")  # one color
    + Legend(show=False)
    + FigureSize(1000, 400)
)
