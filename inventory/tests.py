from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from .models import MotorbikeModel


User = get_user_model()


@override_settings(ALLOWED_HOSTS=['testserver'])
class MotorbikeUploadTests(APITestCase):
	def setUp(self):
		self.user = User.objects.create_user(
			username='inventory-admin',
			password='inventory-pass',
			role=User.Role.ADMIN,
		)
		self.client.force_authenticate(self.user)

	def test_staff_can_create_motorbike_with_image_upload(self):
		model = MotorbikeModel.objects.create(
			brand='Bajaj',
			model_name='Boxer',
			engine_cc=150,
			bike_type='commuter',
		)
		buffer = BytesIO()
		Image.new('RGB', (1, 1), color='red').save(buffer, format='PNG')
		image_bytes = buffer.getvalue()
		image_file = SimpleUploadedFile('bike.png', image_bytes, content_type='image/png')

		response = self.client.post(
			'/api/inventory/',
			{
				'model': model.id,
				'color': 'red',
				'year': 2026,
				'chassis_number': 'CHASSIS-UPLOAD-001',
				'engine_number': 'ENGINE-UPLOAD-001',
				'price': '3500000.00',
				'status': 'available',
				'image': image_file,
			},
			format='multipart',
		)

		self.assertEqual(response.status_code, status.HTTP_201_CREATED)
		self.assertTrue(response.data['image'])
