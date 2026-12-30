import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/features/config/admin_profile_dialog.dart';

// Shared seller gating logic for admin screens.
mixin SellerGateMixin<T extends StatefulWidget> on State<T> {
  Future<bool> ensureSellerProfile() async {
    final state = context.read<AppState>();
    if (!state.isLoggedIn) {
      showMessage(context, 'Entre com seu email primeiro.');
      return false;
    }
    try {
      await state.userRepository.getAdminProfile();
      if (!mounted) return false;
      return true;
    } catch (_) {
      if (!mounted) return false;
      final payload = await openAdminProfileDialog(context);
      if (!mounted) return false;
      if (payload == null) {
        return false;
      }
      try {
        await state.upgradeToAdmin(payload);
        if (!mounted) return false;
        return true;
      } catch (_) {
        if (!mounted) return false;
        showMessage(context, 'Erro ao salvar perfil vendedor.');
        return false;
      }
    }
  }
}

class SellerRequiredView extends StatelessWidget {
  const SellerRequiredView({
    super.key,
    required this.message,
    required this.onPressed,
    this.actionLabel = 'Cadastrar perfil vendedor',
  });

  final String message;
  final String actionLabel;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(message, textAlign: TextAlign.center),
            const SizedBox(height: 12),
            PrimaryButton(
              onPressed: onPressed,
              label: actionLabel,
              fullWidth: false,
            ),
          ],
        ),
      ),
    );
  }
}
