from ucimlrepo import fetch_ucirepo
import pandas as pd

# Fetch Student Performance dataset
student_performance = fetch_ucirepo(id=320)

# Get features and targets
X = student_performance.data.features
y = student_performance.data.targets

# Combine data
df = pd.concat([X, y], axis=1)

# Display data
print("Dataset Shape:")
print(df.shape)

print("\nFirst 5 rows:")
print(df.head())
print("Length of DataFrame:")
print(len(df))