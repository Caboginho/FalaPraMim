import 'package:flutter/material.dart';

import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/models/admin_profile.dart';

Future<Map<String, dynamic>?> openAdminProfileDialog(
  BuildContext context, {
  AdminProfile? initial,
}) {
  final businessController =
      TextEditingController(text: initial?.businessName ?? '');
  final contactController = TextEditingController(text: initial?.contactName ?? '');
  final phoneController = TextEditingController(text: initial?.phone ?? '');
  final addressController = TextEditingController(text: initial?.addressLine ?? '');
  final cityController = TextEditingController(text: initial?.city ?? '');
  final stateController = TextEditingController(text: initial?.state ?? '');
  final postalController = TextEditingController(text: initial?.postalCode ?? '');
  final cpfController = TextEditingController(text: initial?.cpfCnpj ?? '');
  final pixController = TextEditingController(text: initial?.pixKey ?? '');
  final bankController = TextEditingController(text: initial?.bankName ?? '');
  final agencyController = TextEditingController(text: initial?.bankAgency ?? '');
  final accountController = TextEditingController(text: initial?.bankAccount ?? '');
  final formKey = GlobalKey<FormState>();

  return showDialog<Map<String, dynamic>>(
    context: context,
    builder: (context) {
      return AlertDialog(
        title: const Text('Perfil do vendedor'),
        content: SizedBox(
          width: 420,
          child: Form(
            key: formKey,
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Align(
                    alignment: Alignment.centerLeft,
                    child: Text(
                      'Empresa',
                      style: TextStyle(fontWeight: FontWeight.bold),
                    ),
                  ),
                  const SizedBox(height: 8),
                  AppTextFormField(
                    controller: businessController,
                    label: 'Nome do negocio',
                    validator: _required,
                  ),
                  AppTextFormField(
                    controller: contactController,
                    label: 'Contato',
                    validator: _required,
                  ),
                  AppTextFormField(
                    controller: phoneController,
                    label: 'Telefone',
                    validator: _required,
                  ),
                  AppTextFormField(
                    controller: addressController,
                    label: 'Endereco',
                    validator: _required,
                  ),
                  Row(
                    children: [
                      Expanded(
                        child: AppTextFormField(
                          controller: cityController,
                          label: 'Cidade',
                          validator: _required,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: AppTextFormField(
                          controller: stateController,
                          label: 'Estado',
                          validator: _required,
                        ),
                      ),
                    ],
                  ),
                  AppTextFormField(
                    controller: postalController,
                    label: 'CEP',
                    validator: _required,
                  ),
                  const SizedBox(height: 12),
                  const Align(
                    alignment: Alignment.centerLeft,
                    child: Text(
                      'Documentos',
                      style: TextStyle(fontWeight: FontWeight.bold),
                    ),
                  ),
                  const SizedBox(height: 8),
                  AppTextFormField(
                    controller: cpfController,
                    label: 'CPF/CNPJ',
                    validator: _required,
                  ),
                  const SizedBox(height: 12),
                  const Align(
                    alignment: Alignment.centerLeft,
                    child: Text(
                      'Pagamento',
                      style: TextStyle(fontWeight: FontWeight.bold),
                    ),
                  ),
                  const SizedBox(height: 8),
                  AppTextFormField(
                    controller: pixController,
                    label: 'Chave PIX',
                    validator: _required,
                  ),
                  AppTextFormField(
                    controller: bankController,
                    label: 'Banco',
                    validator: _required,
                  ),
                  Row(
                    children: [
                      Expanded(
                        child: AppTextFormField(
                          controller: agencyController,
                          label: 'Agencia',
                          validator: _required,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: AppTextFormField(
                          controller: accountController,
                          label: 'Conta',
                          validator: _required,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ),
        actions: [
          TertiaryButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Cancelar'),
          ),
          PrimaryButton(
            onPressed: () {
              if (formKey.currentState?.validate() != true) {
                return;
              }
              Navigator.of(context).pop({
                'business_name': businessController.text.trim(),
                'contact_name': contactController.text.trim(),
                'phone': phoneController.text.trim(),
                'address_line': addressController.text.trim(),
                'city': cityController.text.trim(),
                'state': stateController.text.trim(),
                'postal_code': postalController.text.trim(),
                'cpf_cnpj': cpfController.text.trim(),
                'pix_key': pixController.text.trim(),
                'bank_name': bankController.text.trim(),
                'bank_agency': agencyController.text.trim(),
                'bank_account': accountController.text.trim(),
              });
            },
            child: const Text('Salvar'),
          ),
        ],
      );
    },
  );
}

String? _required(String? value) {
  if (value == null || value.trim().isEmpty) {
    return 'Obrigatorio';
  }
  return null;
}

