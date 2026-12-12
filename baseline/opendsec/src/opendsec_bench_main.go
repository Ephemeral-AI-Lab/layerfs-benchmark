package main

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"

	"github.com/kernflux/opendsec/internal/images"
)

func fatal(err error) {
	fmt.Fprintf(os.Stderr, "error: %v\n", err)
	os.Exit(1)
}

func emit(v any) {
	b, _ := json.Marshal(v)
	fmt.Println(string(b))
}

func main() {
	if len(os.Args) < 2 {
		fatal(fmt.Errorf("usage: opendsec-bench <init-store|publish-layer|pack-diff|merge-layers|build-erofs|lowerdirs> ..."))
	}
	sub := os.Args[1]
	fs := flag.NewFlagSet(sub, flag.ExitOnError)

	switch sub {
	case "init-store":
		storeDir := fs.String("store", "", "store root")
		fs.Parse(os.Args[2:])
		if _, err := images.NewStore(*storeDir); err != nil {
			fatal(err)
		}
		emit(map[string]any{"ok": true, "store": *storeDir})

	case "publish-layer":
		storeDir := fs.String("store", "", "store root")
		srcDir := fs.String("src", "", "source rootfs dir")
		name := fs.String("image", "", "optional manifest name proj/repo:tag")
		fs.Parse(os.Args[2:])
		st := images.OpenStore(*storeDir)
		id := images.NewDiffLayerID()
		meta, err := st.PublishLayerDir(id, *srcDir, nil, nil, images.LayerMeta{
			ID:        id,
			Source:    "seed",
			CreatedAt: float64(time.Now().Unix()),
		})
		if err != nil {
			fatal(err)
		}
		if *name != "" {
			m := &images.Manifest{
				Name:      *name,
				Layers:    []string{id},
				CreatedAt: float64(time.Now().Unix()),
				Size:      meta.Size,
			}
			if err := st.PutManifest(m, true); err != nil {
				fatal(err)
			}
		}
		emit(map[string]any{"id": id, "size": meta.Size, "rootfs": st.LayerRootfs(id)})

	case "pack-diff":
		storeDir := fs.String("store", "", "store root")
		upperDir := fs.String("upper", "", "overlay upper dir")
		baseLayers := fs.String("layers", "", "comma-separated bottom-first layer IDs")
		imageName := fs.String("image", "", "optional manifest name")
		fs.Parse(os.Args[2:])
		st := images.OpenStore(*storeDir)
		var base []string
		if *baseLayers != "" {
			base = strings.Split(*baseLayers, ",")
		}
		// lowerdirs expects topmost first
		lower := make([]string, 0, len(base))
		for i := len(base) - 1; i >= 0; i-- {
			lower = append(lower, st.LayerRootfs(base[i]))
		}
		id := images.NewDiffLayerID()
		meta, err := st.PublishLayerDir(id, *upperDir, lower, nil, images.LayerMeta{
			ID:        id,
			Source:    "pack_diff",
			CreatedAt: float64(time.Now().Unix()),
		})
		if err != nil {
			fatal(err)
		}
		allLayers := append(append([]string{}, base...), id)
		if *imageName != "" {
			sz, _ := st.LayersSize(allLayers)
			m := &images.Manifest{
				Name:      *imageName,
				Layers:    allLayers,
				CreatedAt: float64(time.Now().Unix()),
				Size:      sz,
			}
			if err := st.PutManifest(m, true); err != nil {
				fatal(err)
			}
		}
		emit(map[string]any{"id": id, "size": meta.Size, "rootfs": st.LayerRootfs(id), "layers": allLayers})

	case "merge-layers":
		storeDir := fs.String("store", "", "store root")
		layersStr := fs.String("layers", "", "comma-separated bottom-first layer IDs")
		fs.Parse(os.Args[2:])
		st := images.OpenStore(*storeDir)
		layers := strings.Split(*layersStr, ",")
		id := images.NewDiffLayerID()
		meta, err := st.MergeLayers(id, layers, images.LayerMeta{
			ID:        id,
			Source:    "merge",
			CreatedAt: float64(time.Now().Unix()),
		})
		if err != nil {
			fatal(err)
		}
		emit(map[string]any{"id": id, "size": meta.Size, "rootfs": st.LayerRootfs(id)})

	case "build-erofs":
		storeDir := fs.String("store", "", "store root")
		layersStr := fs.String("layers", "", "comma-separated bottom-first layer IDs")
		fs.Parse(os.Args[2:])
		st := images.OpenStore(*storeDir)
		layers := strings.Split(*layersStr, ",")
		path, err := st.VMDisk(context.Background(), layers, func(dst string) error {
			// Flatten if multiple layers, or build directly from single layer rootfs
			src := st.LayerRootfs(layers[0])
			var tmp string
			if len(layers) > 1 {
				id := images.NewDiffLayerID()
				if _, err := st.MergeLayers(id, layers, images.LayerMeta{ID: id, Source: "vmdisk-tmp"}); err != nil {
					return err
				}
				src = st.LayerRootfs(id)
				tmp = filepath.Dir(src)
				defer os.RemoveAll(tmp)
			}
			out, err := exec.Command("mkfs.erofs", "--quiet", dst, src).CombinedOutput()
			if err != nil {
				return fmt.Errorf("mkfs.erofs: %v: %s", err, out)
			}
			return nil
		})
		if err != nil {
			fatal(err)
		}
		fi, _ := os.Stat(path)
		var sz int64
		if fi != nil {
			sz = fi.Size()
		}
		emit(map[string]any{"erofs": path, "size": sz})

	default:
		fatal(fmt.Errorf("unknown subcommand: %s", sub))
	}
}
