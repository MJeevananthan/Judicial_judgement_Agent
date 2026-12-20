
from modules.summarization import generate_summary

sample_judgment = """
The Supreme Court of India heard a case regarding
the right to education. The petitioner argued that
every child should have access to free and compulsory
education. The court examined the constitutional
provisions and relevant laws. The court dismissed
the petition based on the facts presented.
"""

summary = generate_summary(sample_judgment)

print("JUDGMENT SUMMARY")
print("----------------")
print(summary)
