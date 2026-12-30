import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/features/admin/seller_gate.dart';
import 'package:falapramim/src/models/purchase.dart';
import 'package:falapramim/src/models/raw_material.dart';
import 'package:falapramim/src/models/supplier.dart';

class AdminPurchasesScreen extends StatefulWidget {
  const AdminPurchasesScreen({super.key});

  @override
  State<AdminPurchasesScreen> createState() => _AdminPurchasesScreenState();
}

class _AdminPurchasesScreenState extends State<AdminPurchasesScreen>
    with SellerGateMixin {
  Future<List<Purchase>>? _future;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= _load();
  }

  Future<List<Purchase>> _load() {
    return context.read<AppState>().purchaseRepository.list();
  }

  Future<void> _refresh() async {
    setState(() {
      _future = _load();
    });
    await _future;
  }

  @override
  Widget build(BuildContext context) {
    // Fluxo principal: lista de compras com criação, atualização e anexos.
    return Scaffold(
      floatingActionButton: FloatingActionButton(
        onPressed: () => _openCreate(),
        child: const Icon(Icons.add),
      ),
      body: FutureBuilder<List<Purchase>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return SellerRequiredView(
              message: 'Para gerenciar compras, complete o perfil vendedor.',
              onPressed: _handleSellerCta,
            );
          }
          final items = snapshot.data ?? [];
          if (items.isEmpty) {
            return const Center(child: Text('Nenhuma compra registrada.'));
          }
          return RefreshIndicator(
            onRefresh: _refresh,
            child: ListView.separated(
              padding: const EdgeInsets.all(16),
              itemBuilder: (context, index) {
                final purchase = items[index];
                return Card(
                  child: ListTile(
                    title: Text(purchase.supplierName),
                    subtitle: Text(purchase.status),
                    trailing: Wrap(
                      spacing: 8,
                      children: [
                        Text(formatCurrency(purchase.totalCents)),
                        if (purchase.attachments.isNotEmpty)
                          Chip(
                            label:
                                Text('${purchase.attachments.length} anexos'),
                          ),
                        IconButton(
                          icon: const Icon(Icons.attach_file),
                          onPressed: () => _uploadAttachment(purchase),
                        ),
                        PopupMenuButton<String>(
                          onSelected: (value) => _updateStatus(purchase, value),
                          itemBuilder: (context) => const [
                            PopupMenuItem(
                              value: 'REQUESTED',
                              child: Text('Solicitada'),
                            ),
                            PopupMenuItem(
                              value: 'RECEIVED',
                              child: Text('Recebida'),
                            ),
                            PopupMenuItem(
                              value: 'CANCELED',
                              child: Text('Cancelada'),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                );
              },
              separatorBuilder: (_, __) => const SizedBox(height: 12),
              itemCount: items.length,
            ),
          );
        },
      ),
    );
  }

  Future<void> _openCreate() async {
    final allowed = await ensureSellerProfile();
    if (!allowed) {
      return;
    }
    if (!mounted) return;
    final materials =
        await context.read<AppState>().rawMaterialRepository.list();
    if (!mounted) {
      return;
    }
    if (materials.isEmpty) {
      _showMessage('Cadastre materia-prima antes de criar compras.');
      return;
    }
    final vendors =
        await context.read<AppState>().supplierRepository.listPlatformVendors();
    if (!mounted) return;
    final result = await showDialog<_PurchaseFormResult>(
      context: context,
      builder: (context) => _PurchaseEditorDialog(
        materials: materials,
        vendors: vendors,
      ),
    );
    if (!mounted) return;
    if (result == null) {
      return;
    }
    try {
      await context.read<AppState>().purchaseRepository.create(
            supplier: result.supplierPayload,
            items: result.items,
          );
      if (!mounted) return;
      context.read<AppState>().bumpProducts();
      await _refresh();
    } on ApiException catch (error) {
      if (!mounted) return;
      _showMessage(error.message);
    } catch (_) {
      if (!mounted) return;
      _showMessage('Erro ao criar compra.');
    }
  }

  Future<void> _updateStatus(Purchase purchase, String status) async {
    try {
      await context
          .read<AppState>()
          .purchaseRepository
          .updateStatus(id: purchase.id, status: status);
      if (!mounted) return;
      context.read<AppState>().bumpProducts();
      await _refresh();
    } on ApiException catch (error) {
      if (!mounted) return;
      _showMessage(error.message);
    } catch (_) {
      if (!mounted) return;
      _showMessage('Erro ao atualizar compra.');
    }
  }

  Future<void> _uploadAttachment(Purchase purchase) async {
    final selection = await FilePicker.pickFiles(
      type: FileType.custom,
      allowedExtensions: ['pdf', 'png', 'jpg', 'jpeg'],
    );
    if (!mounted) return;
    if (selection.isEmpty) {
      return;
    }
    final file = selection.first;
    try {
      await context
          .read<AppState>()
          .purchaseRepository
          .uploadAttachment(purchaseId: purchase.id, file: file);
      if (!mounted) return;
      context.read<AppState>().bumpProducts();
      await _refresh();
      _showMessage('Anexo enviado.');
    } on ApiException catch (error) {
      if (!mounted) return;
      _showMessage(error.message);
    } catch (_) {
      if (!mounted) return;
      _showMessage('Erro ao enviar anexo.');
    }
  }

  void _showMessage(String message) => showMessage(context, message);

  Future<void> _handleSellerCta() async {
    final allowed = await ensureSellerProfile();
    if (allowed) {
      await _refresh();
    }
  }
}

class _PurchaseEditorDialog extends StatefulWidget {
  const _PurchaseEditorDialog({required this.materials, required this.vendors});

  final List<RawMaterial> materials;
  final List<PlatformVendor> vendors;

  @override
  State<_PurchaseEditorDialog> createState() => _PurchaseEditorDialogState();
}

class _PurchaseEditorDialogState extends State<_PurchaseEditorDialog> {
  final TextEditingController _searchController = TextEditingController();
  final TextEditingController _itemSearchController = TextEditingController();
  final TextEditingController _nameController = TextEditingController();
  final TextEditingController _contactController = TextEditingController();
  final TextEditingController _phoneController = TextEditingController();
  final TextEditingController _emailController = TextEditingController();
  final TextEditingController _taxController = TextEditingController();
  final TextEditingController _addressController = TextEditingController();
  final TextEditingController _cityController = TextEditingController();
  final TextEditingController _stateController = TextEditingController();
  final TextEditingController _postalController = TextEditingController();
  final TextEditingController _pixController = TextEditingController();
  final TextEditingController _bankNameController = TextEditingController();
  final TextEditingController _bankAgencyController = TextEditingController();
  final TextEditingController _bankAccountController = TextEditingController();
  final List<_PurchaseItemForm> _items = [];
  String _supplierType = 'platform';
  String? _selectedVendorId;

  @override
  void initState() {
    super.initState();
    final material = widget.materials.first;
    _items.add(_PurchaseItemForm(materialId: material.id));
    _maybeAutofillCost(_items.first, material);
    if (widget.vendors.isNotEmpty) {
      _selectedVendorId = widget.vendors.first.id;
    }
  }

  @override
  void dispose() {
    _searchController.dispose();
    _itemSearchController.dispose();
    _nameController.dispose();
    _contactController.dispose();
    _phoneController.dispose();
    _emailController.dispose();
    _taxController.dispose();
    _addressController.dispose();
    _cityController.dispose();
    _stateController.dispose();
    _postalController.dispose();
    _pixController.dispose();
    _bankNameController.dispose();
    _bankAgencyController.dispose();
    _bankAccountController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    // Ao escolher fornecedor da plataforma, usamos a busca para filtrar vendedores.
    final vendors = widget.vendors
        .where((vendor) =>
            vendor.businessName
                .toLowerCase()
                .contains(_searchController.text.toLowerCase()) ||
            vendor.ownerEmail
                .toLowerCase()
                .contains(_searchController.text.toLowerCase()))
        .toList();
    final selectedVendor = _findVendorById(widget.vendors, _selectedVendorId);
    final availableMaterials = _availableMaterials(selectedVendor);
    final query = _itemSearchController.text.trim().toLowerCase();
    final matches = query.isEmpty
        ? <RawMaterial>[]
        : availableMaterials
            .where((material) => _matchesQuery(material, query))
            .toList();
    return AlertDialog(
      title: const Text('Nova compra'),
      content: SizedBox(
        width: 420,
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              AppDropdownField<String>(
                value: _supplierType,
                decoration:
                    const InputDecoration(labelText: 'Tipo de fornecedor'),
                items: const [
                  DropdownMenuItem(
                      value: 'platform', child: Text('Plataforma')),
                  DropdownMenuItem(value: 'external', child: Text('Externo')),
                ],
                onChanged: (value) => setState(() {
                  _supplierType = value ?? 'platform';
                  _itemSearchController.clear();
                  if (_supplierType == 'platform') {
                    final vendor =
                        _findVendorById(widget.vendors, _selectedVendorId);
                    _ensureItemsForVendor(vendor);
                  }
                }),
              ),
              const SizedBox(height: 12),
              if (_supplierType == 'platform') ...[
                AppTextField(
                  controller: _searchController,
                  decoration: const InputDecoration(
                    labelText: 'Buscar vendedor',
                    prefixIcon: Icon(Icons.search),
                  ),
                  onChanged: (_) => setState(() {}),
                ),
                const SizedBox(height: 12),
                AppDropdownField<String>(
                  value: _selectedVendorId,
                  decoration: const InputDecoration(labelText: 'Vendedor'),
                  items: vendors
                      .map(
                        (vendor) => DropdownMenuItem(
                          value: vendor.id,
                          child: Text(vendor.businessName),
                        ),
                      )
                      .toList(),
                  onChanged: (value) => setState(() {
                    _selectedVendorId = value;
                    _itemSearchController.clear();
                    final vendor = _findVendorById(widget.vendors, value);
                    _ensureItemsForVendor(vendor);
                  }),
                ),
                const SizedBox(height: 12),
                if (selectedVendor == null)
                  const Align(
                    alignment: Alignment.centerLeft,
                    child: Text('Selecione um vendedor para buscar itens.'),
                  )
                else
                  _buildItemSearch(availableMaterials, matches),
              ] else ...[
                _buildItemSearch(availableMaterials, matches),
                const SizedBox(height: 12),
                AppTextField(
                  controller: _nameController,
                  decoration:
                      const InputDecoration(labelText: 'Nome fornecedor'),
                ),
                const SizedBox(height: 8),
                AppTextField(
                  controller: _contactController,
                  decoration: const InputDecoration(labelText: 'Contato'),
                ),
                const SizedBox(height: 8),
                AppTextField(
                  controller: _phoneController,
                  decoration: const InputDecoration(labelText: 'Telefone'),
                ),
                const SizedBox(height: 8),
                AppTextField(
                  controller: _emailController,
                  decoration: const InputDecoration(labelText: 'Email'),
                ),
                const SizedBox(height: 8),
                AppTextField(
                  controller: _taxController,
                  decoration: const InputDecoration(labelText: 'CPF/CNPJ'),
                ),
                const SizedBox(height: 8),
                AppTextField(
                  controller: _addressController,
                  decoration: const InputDecoration(labelText: 'Endereco'),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: AppTextField(
                        controller: _cityController,
                        decoration: const InputDecoration(labelText: 'Cidade'),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: AppTextField(
                        controller: _stateController,
                        decoration: const InputDecoration(labelText: 'Estado'),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                AppTextField(
                  controller: _postalController,
                  decoration: const InputDecoration(labelText: 'CEP'),
                ),
                const SizedBox(height: 8),
                AppTextField(
                  controller: _pixController,
                  decoration: const InputDecoration(labelText: 'Chave PIX'),
                ),
                const SizedBox(height: 8),
                AppTextField(
                  controller: _bankNameController,
                  decoration: const InputDecoration(labelText: 'Banco'),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: AppTextField(
                        controller: _bankAgencyController,
                        decoration: const InputDecoration(labelText: 'Agencia'),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: AppTextField(
                        controller: _bankAccountController,
                        decoration: const InputDecoration(labelText: 'Conta'),
                      ),
                    ),
                  ],
                ),
              ],
              const SizedBox(height: 12),
              ..._items.asMap().entries.map((entry) => _buildItem(
                    entry.key,
                    entry.value,
                    availableMaterials,
                  )),
              TertiaryButton(
                onPressed: _addItem,
                icon: Icons.add,
                child: const Text('Adicionar item'),
              ),
            ],
          ),
        ),
      ),
      actions: [
        TertiaryButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Cancelar'),
        ),
        PrimaryButton(
          onPressed: _submit,
          child: const Text('Salvar'),
        ),
      ],
    );
  }

  Widget _buildItem(
    int index,
    _PurchaseItemForm item,
    List<RawMaterial> materials,
  ) {
    final options = materials.isNotEmpty ? materials : widget.materials;
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        children: [
          Expanded(
            child: AppDropdownField<String>(
              value: item.materialId,
              items: options
                  .map(
                    (material) => DropdownMenuItem(
                      value: material.id,
                      child: Text(material.name),
                    ),
                  )
                  .toList(),
              onChanged: (value) => setState(() {
                item.materialId = value ?? item.materialId;
                final material = widget.materials.firstWhere(
                  (material) => material.id == item.materialId,
                  orElse: () => options.first,
                );
                _maybeAutofillCost(item, material);
              }),
              decoration: const InputDecoration(labelText: 'Materia-prima'),
            ),
          ),
          const SizedBox(width: 8),
          SizedBox(
            width: 70,
            child: AppTextField(
              controller: item.quantityController,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: 'Qtd'),
            ),
          ),
          const SizedBox(width: 8),
          SizedBox(
            width: 90,
            child: AppTextField(
              controller: item.costController,
              keyboardType:
                  const TextInputType.numberWithOptions(decimal: true),
              decoration: const InputDecoration(labelText: 'Custo'),
            ),
          ),
          IconButton(
            onPressed: () => _removeItem(index),
            icon: const Icon(Icons.delete, color: Color(0xFFF44336)),
          ),
        ],
      ),
    );
  }

  void _addItem() {
    setState(() {
      _items.add(_PurchaseItemForm(materialId: widget.materials.first.id));
    });
  }

  void _removeItem(int index) {
    if (_items.length <= 1) {
      return;
    }
    setState(() {
      _items.removeAt(index);
    });
  }

  Widget _buildItemSearch(
    List<RawMaterial> materials,
    List<RawMaterial> matches,
  ) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        AppTextField(
          controller: _itemSearchController,
          decoration: const InputDecoration(
            labelText: 'Buscar insumo/servico',
            prefixIcon: Icon(Icons.search),
          ),
          onChanged: (_) => setState(() {}),
        ),
        const SizedBox(height: 8),
        if (materials.isEmpty)
          const Text('Nenhum item associado ao fornecedor selecionado.')
        else if (matches.isEmpty && _itemSearchController.text.isNotEmpty)
          const Text('Nenhum resultado para a busca.'),
        if (matches.isNotEmpty)
          ListView.separated(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            itemBuilder: (context, index) {
              final material = matches[index];
              final source = material.sourceProduct?.name;
              return ListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(material.name),
                subtitle:
                    source == null ? null : Text('Relacionado a: $source'),
                onTap: () => _applyMaterialSelection(material),
              );
            },
            separatorBuilder: (_, __) => const Divider(height: 1),
            itemCount: matches.length,
          ),
      ],
    );
  }

  List<RawMaterial> _availableMaterials(PlatformVendor? vendor) {
    if (_supplierType != 'platform' || vendor == null) {
      return widget.materials;
    }
    return widget.materials
        .where(
          (material) => material.sourceProduct?.ownerEmail == vendor.ownerEmail,
        )
        .toList();
  }

  void _ensureItemsForVendor(PlatformVendor? vendor) {
    if (_supplierType != 'platform') {
      return;
    }
    final allowed = _availableMaterials(vendor);
    if (allowed.isEmpty) {
      return;
    }
    final allowedIds = allowed.map((material) => material.id).toSet();
    for (final item in _items) {
      if (!allowedIds.contains(item.materialId)) {
        item.materialId = allowed.first.id;
        _maybeAutofillCost(item, allowed.first);
      }
    }
  }

  bool _matchesQuery(RawMaterial material, String query) {
    final name = material.name.toLowerCase();
    final sourceName = material.sourceProduct?.name.toLowerCase() ?? '';
    return name.contains(query) || sourceName.contains(query);
  }

  void _applyMaterialSelection(RawMaterial material) {
    setState(() {
      final existingIndex = _items.indexWhere(
        (item) => item.materialId == material.id,
      );
      final item = existingIndex >= 0
          ? _items[existingIndex]
          : _PurchaseItemForm(materialId: material.id);
      item.materialId = material.id;
      _maybeAutofillCost(item, material);
      if (existingIndex < 0) {
        _items.add(item);
      }
      _itemSearchController.clear();
    });
  }

  void _maybeAutofillCost(_PurchaseItemForm item, RawMaterial material) {
    final raw = item.costController.text.trim();
    final parsed = double.tryParse(raw.replaceAll(',', '.')) ?? 0;
    if (parsed > 0) {
      return;
    }
    item.costController.text = (material.costCents / 100).toStringAsFixed(2);
  }

  PlatformVendor? _findVendorById(List<PlatformVendor> vendors, String? id) {
    if (id == null) {
      return null;
    }
    for (final vendor in vendors) {
      if (vendor.id == id) {
        return vendor;
      }
    }
    return null;
  }

  void _submit() {
    // Monta o payload de compra a partir dos itens e do fornecedor selecionado.
    final items = _items
        .map((item) => item.toPayload())
        .where((payload) => payload != null)
        .cast<Map<String, dynamic>>()
        .toList();
    if (items.isEmpty) {
      showMessage(context, 'Adicione itens validos.');
      return;
    }
    Map<String, dynamic>? supplierPayload;
    if (_supplierType == 'platform') {
      if (_selectedVendorId == null) {
        showMessage(context, 'Selecione um vendedor.');
        return;
      }
      final vendor = _findVendorById(widget.vendors, _selectedVendorId);
      if (vendor == null) {
        showMessage(context, 'Selecione um vendedor valido.');
        return;
      }
      final allowedIds =
          _availableMaterials(vendor).map((material) => material.id).toSet();
      final invalidItems = _items
          .where((item) => !allowedIds.contains(item.materialId))
          .toList();
      if (invalidItems.isNotEmpty) {
        showMessage(
          context,
          'Selecione apenas itens vinculados ao vendedor.',
        );
        return;
      }
      supplierPayload = {
        'supplier_type': 'platform',
        'admin_profile_id': _selectedVendorId,
      };
    } else {
      final name = _nameController.text.trim();
      if (name.isEmpty) {
        showMessage(context, 'Informe o fornecedor.');
        return;
      }
      supplierPayload = {
        'supplier_type': 'external',
        'name': name,
        if (_contactController.text.trim().isNotEmpty)
          'contact_name': _contactController.text.trim(),
        if (_phoneController.text.trim().isNotEmpty)
          'phone': _phoneController.text.trim(),
        if (_emailController.text.trim().isNotEmpty)
          'email': _emailController.text.trim(),
        if (_taxController.text.trim().isNotEmpty)
          'tax_id': _taxController.text.trim(),
        if (_addressController.text.trim().isNotEmpty)
          'address_line': _addressController.text.trim(),
        if (_cityController.text.trim().isNotEmpty)
          'city': _cityController.text.trim(),
        if (_stateController.text.trim().isNotEmpty)
          'state': _stateController.text.trim(),
        if (_postalController.text.trim().isNotEmpty)
          'postal_code': _postalController.text.trim(),
        if (_pixController.text.trim().isNotEmpty)
          'pix_key': _pixController.text.trim(),
        if (_bankNameController.text.trim().isNotEmpty)
          'bank_name': _bankNameController.text.trim(),
        if (_bankAgencyController.text.trim().isNotEmpty)
          'bank_agency': _bankAgencyController.text.trim(),
        if (_bankAccountController.text.trim().isNotEmpty)
          'bank_account': _bankAccountController.text.trim(),
      };
    }
    Navigator.of(context).pop(
      _PurchaseFormResult(supplierPayload: supplierPayload, items: items),
    );
  }
}

class _PurchaseItemForm {
  _PurchaseItemForm({required this.materialId})
      : quantityController = TextEditingController(text: '1'),
        costController = TextEditingController(text: '0');

  String materialId;
  final TextEditingController quantityController;
  final TextEditingController costController;

  Map<String, dynamic>? toPayload() {
    final qty = int.tryParse(quantityController.text.trim()) ?? 0;
    final costValue =
        double.tryParse(costController.text.trim().replaceAll(',', '.')) ?? 0;
    if (qty <= 0) {
      return null;
    }
    return {
      'raw_material_id': materialId,
      'quantity': qty,
      'unit_cost_cents': (costValue * 100).round(),
    };
  }
}

class _PurchaseFormResult {
  _PurchaseFormResult({required this.supplierPayload, required this.items});

  final Map<String, dynamic>? supplierPayload;
  final List<Map<String, dynamic>> items;
}
