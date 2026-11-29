import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';

import 'classifier.dart';
import 'identify_config.dart';

class ResNetClassifier implements Classifier {
  const ResNetClassifier();

  static const _channel = MethodChannel('marinesee/resnet');

  @override
  Future<IdentifyResult> identify(XFile image) async {
    try {
      final result = await _channel.invokeMapMethod<String, Object>(
        'identify',
        await image.readAsBytes(),
      );
      final slug = result?['slug'];
      final score = result?['confidence'];
      if (slug is! String ||
          slug.isEmpty ||
          score is! num ||
          !score.isFinite ||
          score < 0 ||
          score > 1) {
        return _error;
      }
      final confidence = score.toDouble();
      if (confidence < IdentifyConfig.lowConfidence) {
        return const IdentifyResult(status: IdentifyStatus.lowConfidence);
      }
      return IdentifyResult(
        slug: slug,
        confidence: confidence,
        status: IdentifyStatus.ok,
      );
    } on Exception {
      return _error;
    }
  }

  static const _error = IdentifyResult(
    status: IdentifyStatus.error,
    message: 'Identification could not read this photo. Try another photo.',
  );
}
