from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

width, height = A4

c = canvas.Canvas("coordinate_test.pdf", pagesize=A4)

# Background
c.drawImage("5.jpg", 0, 0, width=width, height=height)

c.setFont("Helvetica", 6)

# Draw vertical lines every 50 units
for x in range(0, int(width), 50):
    c.drawString(x, height - 20, str(x))
    c.line(x, 0, x, height)

# Draw horizontal lines every 50 units
for y in range(0, int(height), 50):
    c.drawString(0, y, str(y))
    c.line(0, y, width, y)

# ------------------------------
# PAGE 2 – COORDINATE GRID TEST
# ------------------------------

c.showPage()  # move to new page

# Draw Page 2 background
c.drawImage("6.jpg", 0, 0, width=width, height=height)

c.setFont("Helvetica", 6)

# Vertical grid lines
for x in range(0, int(width), 50):
    c.drawString(x, height - 20, str(x))
    c.line(x, 0, x, height)

# Horizontal grid lines
for y in range(0, int(height), 50):
    c.drawString(0, y, str(y))
    c.line(0, y, width, y)

c.showPage()

c.save()