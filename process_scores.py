import pandas as pd

df = pd.read_csv(r'C:\Users\user\AppData\Local\Temp\g11_s21_itlcffwo\scores.csv')
df_cleaned = df.dropna().drop_duplicates()
avg_score = df_cleaned['score'].mean()

with open(r'C:\Users\user\AppData\Local\Temp\g11_s21_itlcffwo\avg.txt', 'w') as f:
    f.write(str(avg_score))
