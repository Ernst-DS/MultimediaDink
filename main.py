import math
import time
from math import log10
from pprint import pprint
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

def generate_dct_matrix(dim=8):
	ans = []
	for y in range(dim):
		row = []
		if y == 0:
			alpha = 1.0 / math.sqrt(dim)
		else:
			alpha = math.sqrt(2.0 / dim)
		for x in range(dim):
			row.append(alpha * math.cos(math.pi * y * (2 * x + 1) / (2 * dim)))
		ans.append(row)
	return ans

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
	mse = mean_squared_error(original, changed)
	if mse == 0:
		return float("inf")
	return 10 * log10(variance(original)/mse)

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

def transpose_matrix(matrix):
	new_matrix = []
	for x in range(len(matrix[0])):
		row = []
		for y in range(len(matrix)):
			row.append(matrix[y][x])
		new_matrix.append(row)
	return new_matrix

def channel_discrete_cosine_transform(channel, reverse=False):
	dct_matrix = generate_dct_matrix(dim=8)
	dct_matrix_transposed = transpose_matrix(dct_matrix)
	if reverse:
		return matrix_multiplication(matrix_multiplication(dct_matrix_transposed, channel), dct_matrix)
	return matrix_multiplication(matrix_multiplication(dct_matrix, channel), dct_matrix_transposed)

def block_discrete_cosine_transform(block, reverse=False):
	y_channel, cb_channel, cr_channel = [], [], []
	for y in range(8):
		y_row, cb_row, cr_row = [], [], []
		for x in range(8):
			y_val, cb_val, cr_val = block[y][x]
			y_row.append(y_val)
			cb_row.append(cb_val)
			cr_row.append(cr_val)
		y_channel.append(y_row)
		cb_channel.append(cb_row)
		cr_channel.append(cr_row)
	y_channel_dct = channel_discrete_cosine_transform(y_channel, reverse=reverse)
	cb_channel_dct = channel_discrete_cosine_transform(cb_channel, reverse=reverse)
	cr_channel_dct = channel_discrete_cosine_transform(cr_channel, reverse=reverse)
	block_dct = []
	for y in range(8):
		row = []
		for x in range(8):
			row.append((y_channel_dct[y][x], cb_channel_dct[y][x], cr_channel_dct[y][x]))
		block_dct.append(row)

	return block_dct

def chroma_subsample(img, type="422"):
	if type == "422":
		return [[(row[col_index][0], row[col_index][1], row[col_index][2])
		  if col_index % 2 == 0 else (row[col_index][0], row[col_index - 1][1], row[col_index - 1][2])
		  for col_index in range(len(img[0]))] for row in img]
	elif type == "420":
		return [[(img[row_index][col_index][0], img[row_index][col_index][1], img[row_index][col_index][2])
				 if col_index % 2 == 0 else (img[row_index][col_index][0], img[row_index][col_index - 1][1], img[row_index][col_index - 1][2])
				 for col_index in range(len(img[0]))] if row_index % 2 == 0 else
				[(img[row_index-1][col_index][0], img[row_index-1][col_index][1], img[row_index-1][col_index][2])
				 for col_index in range(len(img[0]))]
				for row_index in range(len(img))]
	return None

def draw_with_info(image, original, sleeptime=3, scale=1):
	draw_scaled_image(image, scale)
	mse = mean_squared_error(original, image)
	snr = signal_to_noise_ratio(original, image)
	psnr = peak_signal_to_noise_ratio(original, image, 255)
	print(f'{mse=}')
	print(f'{snr=}')
	print(f'{psnr=}\n')
	time.sleep(sleeptime)

# TODO: fix work with wrong size
def split_in_blocks(img, block_size):
	result = []

	for y in range(0, len(img), block_size):
		for x in range(0, len(img[0]), block_size):
			block = []
			for a in range(block_size):
				row = []
				for b in range(block_size):
					row.append(img[y + a][x + b])
				block.append(row)
			result.append(block)
	return result

def pad_block(img, multiple):
	if not len(img):
		return None

	result = [ row.copy() for row in img ]

	num_cols = len(img[0])
	num_rows = len(img)

	padding_cols = ( -num_cols ) % multiple
	padding_rows = ( -num_rows ) % multiple

	for row in range(num_rows):
		for i in range(padding_cols):
			result[row].append(img[row][-1])

	last_row = result[-1]
	for i in range(padding_rows):
		result.append(last_row.copy())

	return result

foto = read_image("image.bmp")
checkerboard_image = get_checker_pattern(8, 8)
checkerboard_image_DCT = block_discrete_cosine_transform(checkerboard_image)
checkerboard_image_DCT_RevDCT = block_discrete_cosine_transform(checkerboard_image_DCT, reverse=True)
small_checkerboard_image = get_checker_pattern(5, 5)
padded_small_checkerboard_image = pad_block(small_checkerboard_image, 8)

foto_YCbCr = RGB_to_YCbCr(foto)
foto_YCbCr_422 = chroma_subsample(foto_YCbCr, type="422")
foto_YCbCr_422_RGB = YCbCr_to_RGB(foto_YCbCr_422)
foto_YCbCr_420 = chroma_subsample(foto_YCbCr, type="420")
foto_YCbCr_420_RGB = YCbCr_to_RGB(foto_YCbCr_420)


print("Drawing normal image:")
draw_with_info(foto, foto, sleeptime=5)

print("Drawing 4:2:2 image")
draw_with_info(foto_YCbCr_422_RGB, foto)

#TODO: fix 420
print("Drawing 4:2:0 image")
draw_with_info(foto_YCbCr_420_RGB, foto)

print("Drawing checker pattern image")
draw_with_info(checkerboard_image, checkerboard_image, scale=50)

print("Drawing padded checker pattern image")
draw_with_info(padded_small_checkerboard_image, padded_small_checkerboard_image, scale=50)

print("Drawing DCT checker pattern image")
draw_with_info(checkerboard_image_DCT_RevDCT, checkerboard_image, sleeptime=0, scale=50)

print()
pprint(checkerboard_image)
print("Printing after DCT:")
pprint(checkerboard_image_DCT)

pprint(checkerboard_image_DCT_RevDCT)

assert(mean_squared_error(foto, YCbCr_to_RGB(RGB_to_YCbCr(foto))) < 1)
assert(mean_squared_error(foto, foto) <= 0.000000001)
assert(peak_signal_to_noise_ratio(foto, foto, 255) == float("inf") )
wait_for_close()