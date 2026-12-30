import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/models/business.dart';

mixin SellerGateMixin<T extends StatefulWidget> on State<T> {
  Future<bool> ensureSellerProfile() async {
    final state = context.read<AppState>();
    if (!state.isLoggedIn) {
      showMessage(context, 'Entre com e-mail ou Google para oferecer itens.');
      return false;
    }

    if (state.activeBusiness?.canManage == true) return true;

    final manageable = state.businesses
        .where((item) => item.canManage)
        .toList();
    if (manageable.isEmpty) {
      final name = await _requestBusinessName();
      if (!mounted || name == null) return false;
      try {
        await state.createBusiness(publicName: name);
        return state.isBusinessManager;
      } on ApiException catch (error) {
        if (mounted) showMessage(context, error.message);
        return false;
      } catch (_) {
        if (mounted) showMessage(context, 'Não foi possível criar o negócio.');
        return false;
      }
    }

    if (manageable.length == 1) {
      await state.selectBusiness(manageable.single.id);
      return state.isBusinessManager;
    }

    final businessId = await _chooseBusiness(manageable);
    if (!mounted || businessId == null) return false;
    await state.selectBusiness(businessId);
    return state.isBusinessManager;
  }

  Future<String?> _requestBusinessName() async {
    final controller = TextEditingController();
    final name = await showDialog<String>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Crie seu negócio'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Você continuará comprando com a mesma conta. Depois, poderá '
              'publicar produtos e serviços com preço definido.',
            ),
            const SizedBox(height: 12),
            TextField(
              controller: controller,
              autofocus: true,
              textCapitalization: TextCapitalization.words,
              decoration: const InputDecoration(labelText: 'Nome público'),
            ),
          ],
        ),
        actions: [
          TertiaryButton(
            onPressed: () => Navigator.of(dialogContext).pop(),
            child: const Text('Agora não'),
          ),
          PrimaryButton(
            onPressed: () {
              final value = controller.text.trim();
              if (value.length < 2) return;
              Navigator.of(dialogContext).pop(value);
            },
            child: const Text('Continuar'),
          ),
        ],
      ),
    );
    controller.dispose();
    return name;
  }

  Future<String?> _chooseBusiness(List<Business> businesses) {
    return showDialog<String>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Escolha o negócio'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: businesses
              .map(
                (business) => ListTile(
                  title: Text(business.publicName),
                  subtitle: Text(business.memberRole),
                  onTap: () => Navigator.of(dialogContext).pop(business.id),
                ),
              )
              .toList(),
        ),
        actions: [
          TertiaryButton(
            onPressed: () => Navigator.of(dialogContext).pop(),
            child: const Text('Cancelar'),
          ),
        ],
      ),
    );
  }
}

class SellerRequiredView extends StatelessWidget {
  const SellerRequiredView({
    super.key,
    required this.message,
    required this.onPressed,
    this.actionLabel = 'Criar ou selecionar negócio',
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
