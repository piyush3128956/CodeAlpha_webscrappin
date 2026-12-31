import pandas as pd

# Read our scraped CSV dataset
df = pd.read_csv("custom_scraped_dataset.csv")

# Count total books
print("Total Books:", len(df))

# Display first 5 books
print("\nFirst 5 Books:")
print(df.head())

# Check missing values
print("\nMissing Values:")
print(df.isnull().sum())

# Check duplicate records
print("\nDuplicate URLs:")
print(df["product_url"].duplicated().sum())

import matplotlib.pyplot as plt

# Calculate average price for each rating
avg_price = df.groupby("rating")["price_gbp"].mean()

# Create a bar chart
avg_price.plot(kind="bar", color="skyblue")

# Add labels
plt.title("Average Book Price by Rating")
plt.xlabel("Book Rating")
plt.ylabel("Average Price (£)")

# Display the graph
plt.tight_layout()
plt.savefig("average_price_by_rating.png", dpi=300, bbox_inches="tight")
plt.show()
# Count books in each category
category_count = df["category"].value_counts()

# Select top 10 categories
top_categories = category_count.head(10)

# Create bar graph
top_categories.plot(kind="bar", color="orange")

# Add title and labels
plt.title("Top 10 Book Categories")
plt.xlabel("Book Category")
plt.ylabel("Number of Books")

# Rotate category names
plt.xticks(rotation=45, ha="right")

# Adjust layout
plt.tight_layout()

# Display graph
plt.savefig("top_10_categories.png", dpi=300, bbox_inches="tight")
plt.show()
# Create a scatter plot
plt.scatter(
    df["rating"],
    df["price_gbp"],
    color="green",
    alpha=0.5
)

# Add title and labels
plt.title("Book Price vs Rating")
plt.xlabel("Book Rating")
plt.ylabel("Book Price (£)")

# Display the graph
plt.tight_layout()
plt.savefig("price_vs_rating.png", dpi=300, bbox_inches="tight")
plt.show()

# Calculate correlation
correlation = df["rating"].corr(df["price_gbp"])

print("\nCorrelation between Price and Rating:")
print(correlation)