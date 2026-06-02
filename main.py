import time
from math import log10
import pygame

image = [[(255, 0, 0) if x < 900 else (0, 255, 0) for x in range(1000)] for y in range(1000)]
pygame.display.set_caption("Image")

# kunnen we makkelijk testen per een block
def get_checker_pattern(w, h):
	result = []
	for y in range(h):
		row = []
		for x in range(w):
			if (y + x) % 2 == 0:
				row.append((255, 255, 255))
			else:
				row.append((0, 0, 0))
		result.append(row)
	return result

# cursus pg 74
RGB_to_YBcBr_Matrix = [
	[ 0.2126, 0.7152, 0.0722 ],
	[ -0.09991, -0.33609, 0.437],
	[ 0.615, -0.55861, -0.05639]
]

YBcBr_to_RGB_Matrix = [
	[1.0000000057552385, -0.000005755238519141812, 1.2803242662935868],
	[1.0002143636813245, -0.21436368132465308, -0.38058967336552146],
	[0.9978765356170761, 2.1234643829238373, 0.000011016302000312398]
]

def draw_scaled_image(image, scale):
	result = []
	for y in range(len(image)):
		row = []
		for x in range(len(image[0])):
			for i in range(scale):
				row.append(image[y][x])
		for i in range(scale):
			result.append(row)
	draw_image(result)


def draw_image(image):
	h = len(image)
	w = len(image[0])
	canvas = pygame.display.set_mode((w, h))
	canvas.fill((0, 0, 0))
	for y in range(h):
		for x in range(w):
			try:
				canvas.set_at((x, y), image[y][x])
			except:
				print(image[y][x])
			#pygame.display.update(pygame.Rect(x, y, 1, 1))
	pygame.display.update()

def wait_for_close():
	while True:
		for event in pygame.event.get():
			if event.type == pygame.QUIT:
				pygame.quit()
				return

def mean_squared_error(original, changed):
	assert(len(original) == len(changed))
	assert(len(original[0]) == len(changed[0]))

	squared_errors = 0
	rows = len(original)
	cols = len(original[0])
	chas = len(original[0][0])
	for row_index in range(rows):
		for col_index in range(cols):
			for cha_index in range(chas):
				original_value = original[row_index][col_index][cha_index]
				changed_value = changed[row_index][col_index][cha_index]
				error = original_value - changed_value
				squared_error = error * error
				squared_errors += squared_error
	mse = squared_errors / (rows * cols * chas)
	return mse

def variance(image):
	rows = len(image)
	cols = len(image[0])
	chas = len(image[0][0])
	squared_differences = 0
	for cha_index in range (chas):
		channel_sum = 0
		for row_index in range(rows):
			for col_index in range(cols):
				channel_sum += image[row_index][col_index][cha_index]
		channel_mean = channel_sum / (rows * cols)

		for row_index in range(rows):
			for col_index in range(cols):
				value = image[row_index][col_index][cha_index]
				difference = value - channel_mean
				squared_difference = difference * difference
				squared_differences += squared_difference

	var = squared_differences / (rows * cols * chas)
	return var

def signal_to_noise_ratio(original, changed):
	return 10 * log10(variance(original)/mean_squared_error(original, changed))

def peak_signal_to_noise_ratio(original, changed, max_value):
	mse = mean_squared_error(original, changed)
	if mse == 0:
		return float("inf")
	return 10 * log10(max_value*max_value/mse)

def read_image(image_name):
	with open(image_name, "rb") as image_file:
		data = image_file.read()

	width = int.from_bytes(data[18:22], "little")
	height = int.from_bytes(data[22:26], "little")

	offset = int.from_bytes(data[10:14], "little")

	pixels = []
	for y in range(height):
		row = []
		for x in range(width):
			i = offset + ( height - 1 - y ) * width * 3 + x * 3 # blijkbaar is BMP bottom up
			b, g, r = data[i], data[i+1], data[i+2]
			row.append((r, g, b))
		pixels.append(row)

	return pixels

def matrix_multiplication(m1, m2):
	assert(len(m1[0]) == len(m2))
	result = []

	# elke rij van m1
	for y in range(len(m1)):
		row = []

		# elke rij van m2
		for x in range(len(m2[0])):
			total = 0

			# som van elk element
			for k in range(len(m1[0])):
				total += m1[y][k] * m2[k][x]
			row.append(total)
		result.append(row)
	return result

def clamp(num, min_val, max_val):
	return min(max(num, min_val), max_val)

def clamp_and_round(num, min_val, max_val):
	return clamp(round(num), min_val, max_val)

def transform_image(transform, img, pre_offset=(0,0,0), post_offset=(0,0,0)):
	result = []
	for y in range(len(img)):
		row = []
		for x in range(len(img[0])):
			a, b, c = img[y][x]
			pixel = [[a + pre_offset[0]], [b + pre_offset[1]], [c + pre_offset[2]]]
			out = matrix_multiplication(transform, pixel)
			row.append(tuple((v[0] + post_offset[i]) for i, v in enumerate(out)))
		result.append(row)
	return result

def RGB_to_YCbCr(img):
	return transform_image(RGB_to_YBcBr_Matrix, img, post_offset=(0, 128, 128))

def YCbCr_to_RGB(img):
	return [[(clamp_and_round(color[0], 0, 255), clamp_and_round(color[1], 0, 255), clamp_and_round(color[2], 0, 255)) for color in row] for row in transform_image(YBcBr_to_RGB_Matrix, img, pre_offset=(0, -128, -128))]



#draw_image(image)
foto = read_image("image.bmp")

foto_y = RGB_to_YCbCr(foto)
foto_422 = [[(row[col_index][0], row[col_index][1], row[col_index][2]) if col_index % 2 == 0 else (row[col_index][0], row[col_index-1][1], row[col_index-1][2]) for col_index in range(len(foto[0]))] for row in foto_y]
foto_422_RGB = YCbCr_to_RGB(foto_422)

draw_image(foto)
time.sleep(5)
draw_image(foto_422_RGB)
time.sleep(5)


draw_scaled_image(get_checker_pattern(9, 9), 50)
time.sleep(5)

print(mean_squared_error(foto, foto))
print(mean_squared_error(foto, foto_422_RGB))
print(peak_signal_to_noise_ratio(foto, foto_422_RGB, 255))

assert(mean_squared_error(foto, YCbCr_to_RGB(RGB_to_YCbCr(foto))) < 1)
assert(mean_squared_error(foto, foto) <= 0.000000001)
assert(peak_signal_to_noise_ratio(foto, foto, 255) == float("inf") )
wait_for_close()