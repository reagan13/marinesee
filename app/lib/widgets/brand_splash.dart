import 'package:flutter/material.dart';

import '../theme/tokens.dart';
import 'app_logo.dart';

class BrandSplash extends StatelessWidget {
  const BrandSplash({super.key});

  @override
  Widget build(BuildContext context) {
    final tokens = context.tokens;
    final text = Theme.of(context).textTheme;

    return DecoratedBox(
      decoration: BoxDecoration(gradient: tokens.headerGradient),
      child: SafeArea(
        child: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const AppLogo(size: 112),
              const SizedBox(height: 20),
              Text(
                'MarineSee',
                style: text.displaySmall?.copyWith(
                  color: tokens.onBrand,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                'Seagrass identification for Mati City',
                textAlign: TextAlign.center,
                style: text.bodyMedium?.copyWith(color: tokens.onBrand),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
