using System.Collections;
using System.Collections.Generic;
using UnityEngine;

public class CubeTreasure : MonoBehaviour
{
    public UIManager uiManager;
    public float gazeTime = 1f;

    private float timer = 0f;
    private bool gazing = false;
    private bool triggered = false;
    private Vector3 startPos;
    private Renderer rend;
    

    void Start()
    {
        startPos = transform.position;
        rend = GetComponent<Renderer>();
        
    }

    void Update()
    {
        if (gazing && !triggered)
        {
            timer += Time.deltaTime;
            if (timer >= gazeTime)
            {
                triggered = true;
                rend.material.color = Color.yellow;
                transform.position = startPos + Vector3.up * 2f;
                
                uiManager.ShowMessage("Finally Find Secret Treasure Box jump : Congraduation For Finish Adventure!!!");
            }
        }
    }

    public void OnPointerEnter() => gazing = true;

    public void OnPointerExit()
    {
        gazing = false;
        timer = 0f;
    }
}
