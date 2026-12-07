step = fitted.content().steps[0]  # one step without a slider
marks = [type(mark).__name__ for mark in step.marks[0][0]]
settings = [type(setting).__name__ for setting in step.settings]

print(marks)  # ['Bins', 'Line']
print(settings)  # ['Axis', 'Axis', 'Axis', 'Title']
