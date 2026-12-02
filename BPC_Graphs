import pandas as pd
import matplotlib.pyplot as plt

reliable = pd.read_csv("reliable_players.csv")
less_reliable = pd.read_csv("less_reliable_players.csv")

top10 = reliable.head(10)

# Graph 1: Top 10 reliable players
plt.figure(figsize=(10, 6))
plt.barh(top10["PLAYER_NAME"], top10["BPC"])
plt.gca().invert_yaxis()
plt.xlabel("BPC")
plt.title("Top 10 Reliable Fantasy Players")
plt.tight_layout()
plt.savefig("top10_players.png", dpi=300)
plt.show()

# Graph 2: Participation and reliability
plt.figure(figsize=(10, 6))
plt.scatter(reliable["participation"] * 100,
            reliable["BPC"], label="Reliable")
plt.scatter(less_reliable["participation"] * 100,
            less_reliable["BPC"], label="Less Reliable")
plt.axvline(60, color="red", linestyle="--",
            label="60% Threshold")
plt.xlabel("Participation (%)")
plt.ylabel("BPC")
plt.title("Player Participation vs. BPC")
plt.legend()
plt.tight_layout()
plt.savefig("player_reliability.png", dpi=300)
plt.show()

# Graph 3: Effect of consistency
plt.figure(figsize=(10, 6))
plt.barh(top10["PLAYER_NAME"],
         top10["BPC"], label="BPC", alpha=0.5)
plt.barh(top10["PLAYER_NAME"],
         top10["conservative_projection"],
         label="Conservative Projection")
plt.gca().invert_yaxis()
plt.xlabel("Fantasy Points")
plt.title("Effect of Consistency on Player Projections")
plt.legend()
plt.tight_layout()
plt.savefig("player_consistency.png", dpi=300)
plt.show()
