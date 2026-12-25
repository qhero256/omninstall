// Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
// SPDX-License-Identifier: GPL-3.0-or-later
// Draws a triangle out of sight with the Direct3D asked for (9, 11 or 12), reads it back and writes the card that drew it and the colour:
//   directx.exe 11 C:\result.txt        tests/games_real.py builds it and runs it
#define WIDL_EXPLICIT_AGGREGATE_RETURNS
#include <windows.h>
#include <d3d9.h>
#include <d3d11.h>
#include <d3d12.h>
#include <dxgi1_4.h>
#include <d3dcompiler.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static FILE *out;
static void must(HRESULT hr, const char *what) {
    if (FAILED(hr)) { fprintf(out, "failed: %s 0x%08lx\n", what, (unsigned long)hr); fclose(out); ExitProcess(1); }
}
template <class F> static F from(const char *dll, const char *name) {
    HMODULE m = LoadLibraryA(dll);
    F f = m ? reinterpret_cast<F>(reinterpret_cast<void *>(GetProcAddress(m, name))) : nullptr;
    must(f ? S_OK : E_FAIL, dll);
    return f;
}
static void result(const char *card, const unsigned char *p, bool bgr) {
    fprintf(out, "ok | %s | %d %d %d\n", card, p[bgr ? 2 : 0], p[1], p[bgr ? 0 : 2]);
}
static const char SHADER[] =
    "float4 vs(uint i : SV_VertexID) : SV_Position { return float4(i == 1 ? 3 : -1, i == 2 ? 3 : -1, 0.5, 1); }\n"
    "float4 ps(float4 p : SV_Position) : SV_Target { return float4(0.2, 0.6, 1, 1); }\n";
static ID3DBlob *compile(const char *entry, const char *model) {
    ID3DBlob *code = nullptr, *why = nullptr;
    must(from<pD3DCompile>("d3dcompiler_47.dll", "D3DCompile")(SHADER, strlen(SHADER), nullptr, nullptr, nullptr, entry, model, 0, 0, &code, &why), "D3DCompile");
    return code;
}

static void nine() {
    HWND w = CreateWindowA("STATIC", "", WS_POPUP, 0, 0, 64, 64, nullptr, nullptr, nullptr, nullptr);
    IDirect3D9 *d = from<IDirect3D9 *(WINAPI *)(UINT)>("d3d9.dll", "Direct3DCreate9")(D3D_SDK_VERSION);
    must(d ? S_OK : E_FAIL, "Direct3DCreate9");
    D3DADAPTER_IDENTIFIER9 id = {};
    must(d->GetAdapterIdentifier(0, 0, &id), "GetAdapterIdentifier");
    D3DPRESENT_PARAMETERS pp = {};
    pp.Windowed = TRUE; pp.SwapEffect = D3DSWAPEFFECT_DISCARD; pp.BackBufferFormat = D3DFMT_X8R8G8B8; pp.BackBufferWidth = pp.BackBufferHeight = 64; pp.hDeviceWindow = w;
    IDirect3DDevice9 *dev = nullptr;
    must(d->CreateDevice(0, D3DDEVTYPE_HAL, w, D3DCREATE_HARDWARE_VERTEXPROCESSING, &pp, &dev), "CreateDevice");
    IDirect3DSurface9 *back = nullptr, *mem = nullptr;
    must(dev->GetBackBuffer(0, 0, D3DBACKBUFFER_TYPE_MONO, &back), "GetBackBuffer");
    must(dev->CreateOffscreenPlainSurface(64, 64, D3DFMT_X8R8G8B8, D3DPOOL_SYSTEMMEM, &mem, nullptr), "CreateOffscreenPlainSurface");
    struct { float x, y, z, w; DWORD c; } v[3] = {{-64, -64, 0.5f, 1, 0xff3399ff}, {192, -64, 0.5f, 1, 0xff3399ff}, {-64, 192, 0.5f, 1, 0xff3399ff}};
    dev->Clear(0, nullptr, D3DCLEAR_TARGET, 0, 1, 0);
    must(dev->BeginScene(), "BeginScene");
    dev->SetRenderState(D3DRS_CULLMODE, D3DCULL_NONE);
    dev->SetRenderState(D3DRS_LIGHTING, FALSE);
    dev->SetFVF(D3DFVF_XYZRHW | D3DFVF_DIFFUSE);
    must(dev->DrawPrimitiveUP(D3DPT_TRIANGLELIST, 1, v, sizeof v[0]), "DrawPrimitiveUP");
    dev->EndScene();
    must(dev->GetRenderTargetData(back, mem), "GetRenderTargetData");
    D3DLOCKED_RECT r;
    must(mem->LockRect(&r, nullptr, D3DLOCK_READONLY), "LockRect");
    result(id.Description, static_cast<unsigned char *>(r.pBits) + 20 * r.Pitch + 20 * 4, true);
}

static void eleven() {
    ID3D11Device *dev = nullptr;
    ID3D11DeviceContext *c = nullptr;
    must(from<PFN_D3D11_CREATE_DEVICE>("d3d11.dll", "D3D11CreateDevice")(nullptr, D3D_DRIVER_TYPE_HARDWARE, nullptr, 0, nullptr, 0, D3D11_SDK_VERSION, &dev, nullptr, &c), "D3D11CreateDevice");
    IDXGIDevice *g = nullptr; IDXGIAdapter *a = nullptr; DXGI_ADAPTER_DESC desc = {};
    must(dev->QueryInterface(__uuidof(IDXGIDevice), reinterpret_cast<void **>(&g)), "IDXGIDevice");
    must(g->GetAdapter(&a), "GetAdapter");
    a->GetDesc(&desc);
    char name[256] = "";
    WideCharToMultiByte(CP_UTF8, 0, desc.Description, -1, name, sizeof name, nullptr, nullptr);
    D3D11_TEXTURE2D_DESC t = {64, 64, 1, 1, DXGI_FORMAT_R8G8B8A8_UNORM, {1, 0}, D3D11_USAGE_DEFAULT, D3D11_BIND_RENDER_TARGET, 0, 0};
    ID3D11Texture2D *target = nullptr, *mem = nullptr;
    must(dev->CreateTexture2D(&t, nullptr, &target), "CreateTexture2D");
    t.Usage = D3D11_USAGE_STAGING; t.BindFlags = 0; t.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
    must(dev->CreateTexture2D(&t, nullptr, &mem), "CreateTexture2D staging");
    ID3D11RenderTargetView *view = nullptr;
    must(dev->CreateRenderTargetView(target, nullptr, &view), "CreateRenderTargetView");
    ID3DBlob *vs = compile("vs", "vs_5_0"), *ps = compile("ps", "ps_5_0");
    ID3D11VertexShader *v = nullptr; ID3D11PixelShader *p = nullptr;
    must(dev->CreateVertexShader(vs->GetBufferPointer(), vs->GetBufferSize(), nullptr, &v), "CreateVertexShader");
    must(dev->CreatePixelShader(ps->GetBufferPointer(), ps->GetBufferSize(), nullptr, &p), "CreatePixelShader");
    D3D11_VIEWPORT port = {0, 0, 64, 64, 0, 1};
    c->RSSetViewports(1, &port);
    c->OMSetRenderTargets(1, &view, nullptr);
    c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    c->VSSetShader(v, nullptr, 0);
    c->PSSetShader(p, nullptr, 0);
    D3D11_RASTERIZER_DESC rd = {};
    rd.FillMode = D3D11_FILL_SOLID; rd.CullMode = D3D11_CULL_NONE; rd.DepthClipEnable = TRUE;
    ID3D11RasterizerState *rs = nullptr;
    must(dev->CreateRasterizerState(&rd, &rs), "CreateRasterizerState");
    c->RSSetState(rs);
    c->Draw(3, 0);
    c->CopyResource(mem, target);
    D3D11_MAPPED_SUBRESOURCE m;
    must(c->Map(mem, 0, D3D11_MAP_READ, 0, &m), "Map");
    result(name, static_cast<unsigned char *>(m.pData) + 20 * m.RowPitch + 20 * 4, false);
}

static void twelve() {
    IDXGIFactory4 *f = nullptr; IDXGIAdapter1 *a = nullptr; DXGI_ADAPTER_DESC1 desc = {};
    must(from<HRESULT(WINAPI *)(REFIID, void **)>("dxgi.dll", "CreateDXGIFactory1")(__uuidof(IDXGIFactory4), reinterpret_cast<void **>(&f)), "CreateDXGIFactory1");
    must(f->EnumAdapters1(0, &a), "EnumAdapters1");
    a->GetDesc1(&desc);
    char name[256] = "";
    WideCharToMultiByte(CP_UTF8, 0, desc.Description, -1, name, sizeof name, nullptr, nullptr);
    ID3D12Device *dev = nullptr;
    must(from<PFN_D3D12_CREATE_DEVICE>("d3d12.dll", "D3D12CreateDevice")(a, D3D_FEATURE_LEVEL_11_0, __uuidof(ID3D12Device), reinterpret_cast<void **>(&dev)), "D3D12CreateDevice");
    ID3D12CommandQueue *q = nullptr; ID3D12CommandAllocator *al = nullptr; ID3D12GraphicsCommandList *l = nullptr;
    D3D12_COMMAND_QUEUE_DESC qd = {};
    must(dev->CreateCommandQueue(&qd, __uuidof(ID3D12CommandQueue), reinterpret_cast<void **>(&q)), "CreateCommandQueue");
    must(dev->CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_DIRECT, __uuidof(ID3D12CommandAllocator), reinterpret_cast<void **>(&al)), "CreateCommandAllocator");
    ID3D12RootSignature *root = nullptr; ID3DBlob *rb = nullptr, *why = nullptr;
    D3D12_ROOT_SIGNATURE_DESC rsd = {};
    must(from<PFN_D3D12_SERIALIZE_ROOT_SIGNATURE>("d3d12.dll", "D3D12SerializeRootSignature")(&rsd, D3D_ROOT_SIGNATURE_VERSION_1, &rb, &why), "D3D12SerializeRootSignature");
    must(dev->CreateRootSignature(0, rb->GetBufferPointer(), rb->GetBufferSize(), __uuidof(ID3D12RootSignature), reinterpret_cast<void **>(&root)), "CreateRootSignature");
    ID3DBlob *vs = compile("vs", "vs_5_0"), *ps = compile("ps", "ps_5_0");
    D3D12_GRAPHICS_PIPELINE_STATE_DESC pd = {};
    pd.pRootSignature = root;
    pd.VS = {vs->GetBufferPointer(), vs->GetBufferSize()};
    pd.PS = {ps->GetBufferPointer(), ps->GetBufferSize()};
    pd.BlendState.RenderTarget[0].RenderTargetWriteMask = 15;
    pd.SampleMask = 0xffffffff;
    pd.RasterizerState.FillMode = D3D12_FILL_MODE_SOLID; pd.RasterizerState.CullMode = D3D12_CULL_MODE_NONE;
    pd.PrimitiveTopologyType = D3D12_PRIMITIVE_TOPOLOGY_TYPE_TRIANGLE;
    pd.NumRenderTargets = 1; pd.RTVFormats[0] = DXGI_FORMAT_R8G8B8A8_UNORM; pd.SampleDesc.Count = 1;
    ID3D12PipelineState *pipe = nullptr;
    must(dev->CreateGraphicsPipelineState(&pd, __uuidof(ID3D12PipelineState), reinterpret_cast<void **>(&pipe)), "CreateGraphicsPipelineState");
    D3D12_HEAP_PROPERTIES here = {}, back = {};
    here.Type = D3D12_HEAP_TYPE_DEFAULT; back.Type = D3D12_HEAP_TYPE_READBACK;
    D3D12_RESOURCE_DESC t = {};
    t.Dimension = D3D12_RESOURCE_DIMENSION_TEXTURE2D; t.Width = t.Height = 64; t.DepthOrArraySize = t.MipLevels = 1; t.Format = DXGI_FORMAT_R8G8B8A8_UNORM; t.SampleDesc.Count = 1;
    t.Flags = D3D12_RESOURCE_FLAG_ALLOW_RENDER_TARGET;
    ID3D12Resource *target = nullptr, *mem = nullptr;
    must(dev->CreateCommittedResource(&here, D3D12_HEAP_FLAG_NONE, &t, D3D12_RESOURCE_STATE_RENDER_TARGET, nullptr, __uuidof(ID3D12Resource), reinterpret_cast<void **>(&target)), "CreateCommittedResource");
    D3D12_RESOURCE_DESC b = {};
    b.Dimension = D3D12_RESOURCE_DIMENSION_BUFFER; b.Width = 64 * 256; b.Height = 1; b.DepthOrArraySize = b.MipLevels = 1; b.SampleDesc.Count = 1; b.Layout = D3D12_TEXTURE_LAYOUT_ROW_MAJOR;
    must(dev->CreateCommittedResource(&back, D3D12_HEAP_FLAG_NONE, &b, D3D12_RESOURCE_STATE_COPY_DEST, nullptr, __uuidof(ID3D12Resource), reinterpret_cast<void **>(&mem)), "CreateCommittedResource readback");
    ID3D12DescriptorHeap *heap = nullptr;
    D3D12_DESCRIPTOR_HEAP_DESC hd = {D3D12_DESCRIPTOR_HEAP_TYPE_RTV, 1, D3D12_DESCRIPTOR_HEAP_FLAG_NONE, 0};
    must(dev->CreateDescriptorHeap(&hd, __uuidof(ID3D12DescriptorHeap), reinterpret_cast<void **>(&heap)), "CreateDescriptorHeap");
    D3D12_CPU_DESCRIPTOR_HANDLE rtv = heap->GetCPUDescriptorHandleForHeapStart();
    dev->CreateRenderTargetView(target, nullptr, rtv);
    must(dev->CreateCommandList(0, D3D12_COMMAND_LIST_TYPE_DIRECT, al, pipe, __uuidof(ID3D12GraphicsCommandList), reinterpret_cast<void **>(&l)), "CreateCommandList");
    D3D12_VIEWPORT port = {0, 0, 64, 64, 0, 1};
    D3D12_RECT all = {0, 0, 64, 64};
    l->SetGraphicsRootSignature(root);
    l->RSSetViewports(1, &port);
    l->RSSetScissorRects(1, &all);
    l->OMSetRenderTargets(1, &rtv, FALSE, nullptr);
    l->IASetPrimitiveTopology(D3D_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    l->DrawInstanced(3, 1, 0, 0);
    D3D12_RESOURCE_BARRIER bar = {};
    bar.Type = D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;
    bar.Transition.pResource = target; bar.Transition.StateBefore = D3D12_RESOURCE_STATE_RENDER_TARGET; bar.Transition.StateAfter = D3D12_RESOURCE_STATE_COPY_SOURCE;
    l->ResourceBarrier(1, &bar);
    D3D12_TEXTURE_COPY_LOCATION to = {}, src = {};
    to.pResource = mem; to.Type = D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT;
    to.PlacedFootprint.Footprint = {DXGI_FORMAT_R8G8B8A8_UNORM, 64, 64, 1, 256};
    src.pResource = target; src.Type = D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX;
    l->CopyTextureRegion(&to, 0, 0, 0, &src, nullptr);
    must(l->Close(), "Close");
    ID3D12CommandList *lists[] = {l};
    q->ExecuteCommandLists(1, lists);
    ID3D12Fence *fence = nullptr;
    must(dev->CreateFence(0, D3D12_FENCE_FLAG_NONE, __uuidof(ID3D12Fence), reinterpret_cast<void **>(&fence)), "CreateFence");
    HANDLE done = CreateEventA(nullptr, FALSE, FALSE, nullptr);
    fence->SetEventOnCompletion(1, done);
    q->Signal(fence, 1);
    must(WaitForSingleObject(done, 60000) == WAIT_OBJECT_0 ? S_OK : E_FAIL, "wait");
    void *m = nullptr;
    must(mem->Map(0, nullptr, &m), "Map");
    result(name, static_cast<unsigned char *>(m) + 20 * 256 + 20 * 4, false);
}

int main(int n, char **v) {
    if (n < 3 || !(out = fopen(v[2], "w")))
        return 0;   // opened by itself: nothing to do
    atoi(v[1]) == 9 ? nine() : atoi(v[1]) == 11 ? eleven() : twelve();
    fclose(out);
    ExitProcess(0);
}
