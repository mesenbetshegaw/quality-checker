import 'package:image_picker/image_picker.dart';

class ImageService {
  final ImagePicker _picker = ImagePicker();

  Future<XFile?> capture() => _picker.pickImage(source: ImageSource.camera, imageQuality: 90);
  Future<XFile?> chooseFromGallery() => _picker.pickImage(source: ImageSource.gallery, imageQuality: 90);
}
