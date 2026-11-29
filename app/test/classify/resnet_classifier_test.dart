import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:image_picker/image_picker.dart';
import 'package:marine_see/classify/classifier.dart';
import 'package:marine_see/classify/resnet_classifier.dart';

void main() {
  final binding = TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('marinesee/resnet');
  const classifier = ResNetClassifier();
  final photo = XFile.fromData(Uint8List.fromList([1, 2, 3]));

  tearDown(() {
    binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, null);
  });

  test('passes the photo through and accepts the 70% threshold', () async {
    binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, (call) async {
      expect(call.method, 'identify');
      expect(call.arguments, orderedEquals([1, 2, 3]));
      return {'slug': 'halophila_ovalis', 'confidence': 0.70};
    });
    final prediction = await classifier.identify(photo);
    expect(prediction.status, IdentifyStatus.ok);
    expect(prediction.slug, 'halophila_ovalis');
    expect(prediction.confidence, 0.70);
  });

  test('hides the suggested species below the threshold', () async {
    binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, (call) async {
      return {'slug': 'halophila_ovalis', 'confidence': 0.699};
    });
    final prediction = await classifier.identify(photo);
    expect(prediction.status, IdentifyStatus.lowConfidence);
    expect(prediction.slug, isNull);
  });

  test('returns a recoverable error if native inference fails', () async {
    binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, (call) async {
      throw PlatformException(code: 'identify_failed');
    });
    final prediction = await classifier.identify(photo);
    expect(prediction.status, IdentifyStatus.error);
  });
}
