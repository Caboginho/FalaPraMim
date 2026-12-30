import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/features/admin/seller_gate.dart';
import 'package:falapramim/src/models/product.dart';
import 'package:falapramim/src/models/raw_material.dart';

class AdminRawMaterialsScreen extends StatefulWidget {
  const AdminRawMaterialsScreen({super.key});

  @override
  State<AdminRawMaterialsScreen> createState() =>
      _AdminRawMaterialsScreenState();
}

class _AdminRawMaterialsScreenState extends State<AdminRawMaterialsScreen>
    with SellerGateMixin {
  Future<List<RawMaterial>>? _future;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= _load();
  }

  Future<List<RawMaterial>> _load() {
    return context.read<AppState>().rawMaterialRepository.list();
  }

  Future<void> _refresh() async {
    setState(() {
      _future = _load();
    });
    await _future;
  }

  @override
  Widget build(BuildContext context) {
    // Gestao de materia-prima com estoque e fornecedor vinculado.
    return Scaffold(
      floatingActionButton: FloatingActionButton(
        onPressed: () => _openEditor(),
        child: const Icon(Icons.add),
      ),
      body: FutureBuilder<List<RawMaterial>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return SellerRequiredView(
              message:
                  'Para gerenciar materia-prima, complete o perfil vendedor.',
              onPressed: _handleSellerCta,
            );
          }
          final items = snapshot.data ?? [];
          if (items.isEmpty) {
            return const Center(child: Text('Nenhuma materia-prima.'));
          }
          return RefreshIndicator(
            onRefresh: _refresh,
            child: ListView.separated(
              padding: const EdgeInsets.all(16),
              itemBuilder: (context, index) {
                final material = items[index];
                return Card(
                  child: ListTile(
                    title: Text(material.name),
                    subtitle: Text(
                      '${material.stockQty} ${material.unit} · minimo ${material.minStockQty}',
                    ),
                    trailing: Wrap(
                      spacing: 8,
                      children: [
                        Icon(
                          material.isActive
                              ? Icons.check_circle
                              : Icons.pause_circle,
                          color:
                              material.isActive ? Colors.green : Colors.orange,
                        ),
                        IconButton(
                          icon: const Icon(Icons.edit),
                          onPressed: () => _openEditor(material: material),
                        ),
                        IconButton(
                          icon: const Icon(Icons.delete),
                          onPressed: () => _confirmDelete(material),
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

  Future<void> _openEditor({RawMaterial? material}) async {
    if (material == null) {
      final allowed = await ensureSellerProfile();
      if (!allowed) {
        return;
      }
      if (!mounted) return;
    }
    final products =
        await context.read<AppState>().productRepository.getProducts();
    if (!mounted) return;
    final result = await showDialog<_RawMaterialFormResult>(
      context: context,
      builder: (context) => _RawMaterialEditorDialog(
        material: material,
        products: products,
      ),
    );
    if (!mounted) return;
    if (result == null) {
      return;
    }
    try {
      final repo = context.read<AppState>().rawMaterialRepository;
      if (material == null) {
        await repo.create(
          name: result.name,
          unit: result.unit,
          stockQty: result.stockQty,
          minStockQty: result.minStockQty,
          costCents: result.costCents,
          isActive: result.isActive,
          sourceProductId: result.sourceProductId,
        );
      } else {
        await repo.update(
          id: material.id,
          name: result.name,
          unit: result.unit,
          stockQty: result.stockQty,
          minStockQty: result.minStockQty,
          costCents: result.costCents,
          isActive: result.isActive,
          sourceProductId: result.sourceProductId,
        );
      }
      if (!mounted) return;
      context.read<AppState>().bumpProducts();
      await _refresh();
    } on ApiException catch (error) {
      if (!mounted) return;
      _showMessage(error.message);
    } catch (_) {
      if (!mounted) return;
      _showMessage('Erro ao salvar materia-prima.');
    }
  }

  Future<void> _confirmDelete(RawMaterial material) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Excluir materia-prima'),
        content: Text('Tem certeza que deseja excluir "${material.name}"?'),
        actions: [
          TertiaryButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancelar'),
          ),
          PrimaryButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Excluir'),
          ),
        ],
      ),
    );
    if (!mounted) return;
    if (confirmed != true) {
      return;
    }
    try {
      await context.read<AppState>().rawMaterialRepository.delete(material.id);
      if (!mounted) return;
      context.read<AppState>().bumpProducts();
      await _refresh();
    } on ApiException catch (error) {
      if (!mounted) return;
      _showMessage(error.message);
    } catch (_) {
      if (!mounted) return;
      _showMessage('Erro ao excluir materia-prima.');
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

class _RawMaterialEditorDialog extends StatefulWidget {
  const _RawMaterialEditorDialog({this.material, required this.products});

  final RawMaterial? material;
  final List<Product> products;

  @override
  State<_RawMaterialEditorDialog> createState() =>
      _RawMaterialEditorDialogState();
}

class _RawMaterialEditorDialogState extends State<_RawMaterialEditorDialog> {
  late final TextEditingController _nameController;
  late final TextEditingController _unitController;
  late final TextEditingController _stockController;
  late final TextEditingController _minStockController;
  late final TextEditingController _costController;
  final TextEditingController _sourceSearchController = TextEditingController();
  bool _isActive = true;
  String _sourceProductId = '';

  @override
  void initState() {
    super.initState();
    _nameController = TextEditingController(text: widget.material?.name ?? '');
    _unitController = TextEditingController(text: widget.material?.unit ?? '');
    _stockController = TextEditingController(
      text: widget.material != null ? '${widget.material!.stockQty}' : '0',
    );
    _minStockController = TextEditingController(
      text: widget.material != null ? '${widget.material!.minStockQty}' : '0',
    );
    _costController = TextEditingController(
      text: widget.material != null
          ? (widget.material!.costCents / 100).toStringAsFixed(2)
          : '0',
    );
    _isActive = widget.material?.isActive ?? true;
    _sourceProductId = widget.material?.sourceProductId ?? '';
  }

  @override
  void dispose() {
    _nameController.dispose();
    _unitController.dispose();
    _stockController.dispose();
    _minStockController.dispose();
    _costController.dispose();
    _sourceSearchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final isEditing = widget.material != null;
    final query = _sourceSearchController.text.trim().toLowerCase();
    final filteredProducts = _filterProducts(query);
    final hasSelection = _sourceProductId.isNotEmpty &&
        filteredProducts.any((product) => product.id == _sourceProductId);
    final dropdownValue = hasSelection ? _sourceProductId : '';
    return AlertDialog(
      title: Text(isEditing ? 'Editar materia-prima' : 'Nova materia-prima'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            AppTextField(
              controller: _nameController,
              decoration: const InputDecoration(labelText: 'Nome'),
            ),
            const SizedBox(height: 8),
            AppTextField(
              controller: _unitController,
              decoration: const InputDecoration(labelText: 'Unidade'),
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: AppTextField(
                    controller: _stockController,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(labelText: 'Estoque'),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: AppTextField(
                    controller: _minStockController,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(labelText: 'Minimo'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            AppTextField(
              controller: _costController,
              keyboardType:
                  const TextInputType.numberWithOptions(decimal: true),
              decoration: const InputDecoration(labelText: 'Custo (R\$)'),
            ),
            const SizedBox(height: 8),
            AppTextField(
              controller: _sourceSearchController,
              decoration: const InputDecoration(
                labelText: 'Buscar fornecedor da plataforma',
                prefixIcon: Icon(Icons.search),
              ),
              onChanged: (value) {
                setState(() {
                  final products = _filterProducts(value.trim().toLowerCase());
                  if (_sourceProductId.isNotEmpty &&
                      !products
                          .any((product) => product.id == _sourceProductId)) {
                    _sourceProductId = '';
                  }
                });
              },
            ),
            const SizedBox(height: 8),
            AppDropdownField<String>(
              value: dropdownValue,
              isExpanded: true,
              decoration: const InputDecoration(
                labelText: 'Fornecedor da plataforma',
              ),
              items: [
                const DropdownMenuItem(value: '', child: Text('Nenhum')),
                ...filteredProducts.map(
                  (product) => DropdownMenuItem(
                    value: product.id,
                    child:
                        Text('${product.name} (${product.ownerEmail ?? '-'})'),
                  ),
                ),
              ],
              onChanged: (value) => setState(() {
                _sourceProductId = value ?? '';
                final selected =
                    _findProductById(widget.products, _sourceProductId);
                if (selected != null) {
                  _applySourceProduct(selected);
                }
              }),
            ),
            SwitchListTile(
              value: _isActive,
              title: const Text('Ativo'),
              onChanged: (value) => setState(() => _isActive = value),
            ),
          ],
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

  void _submit() {
    final name = _nameController.text.trim();
    final unit = _unitController.text.trim();
    final stock = int.tryParse(_stockController.text.trim()) ?? 0;
    final minStock = int.tryParse(_minStockController.text.trim()) ?? 0;
    final costValue = double.tryParse(
          _costController.text.trim().replaceAll(',', '.'),
        ) ??
        0;
    if (name.isEmpty || unit.isEmpty) {
      showMessage(context, 'Preencha nome e unidade.');
      return;
    }
    Navigator.of(context).pop(
      _RawMaterialFormResult(
        name: name,
        unit: unit,
        stockQty: stock,
        minStockQty: minStock,
        costCents: (costValue * 100).round(),
        isActive: _isActive,
        sourceProductId: _sourceProductId.isEmpty ? null : _sourceProductId,
      ),
    );
  }

  List<Product> _filterProducts(String query) {
    if (query.isEmpty) {
      return widget.products;
    }
    return widget.products
        .where(
          (product) =>
              product.name.toLowerCase().contains(query) ||
              (product.ownerEmail ?? '').toLowerCase().contains(query),
        )
        .toList();
  }

  Product? _findProductById(List<Product> products, String id) {
    for (final product in products) {
      if (product.id == id) {
        return product;
      }
    }
    return null;
  }

  void _applySourceProduct(Product product) {
    _nameController.text = product.name;
    _unitController.text = 'unid';
    _costController.text = (product.priceCents / 100).toStringAsFixed(2);
  }
}

class _RawMaterialFormResult {
  _RawMaterialFormResult({
    required this.name,
    required this.unit,
    required this.stockQty,
    required this.minStockQty,
    required this.costCents,
    required this.isActive,
    this.sourceProductId,
  });

  final String name;
  final String unit;
  final int stockQty;
  final int minStockQty;
  final int costCents;
  final bool isActive;
  final String? sourceProductId;
}
