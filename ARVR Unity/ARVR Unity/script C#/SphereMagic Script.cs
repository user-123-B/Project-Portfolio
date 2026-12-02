using System.Collections;
using System.Collections.Generic;
using UnityEngine;

public class SphereMagic : MonoBehaviour
{
    public UIManager uiManager;
    public float gazeTime = 1f;

    private float timer = 0f;
    private bool gazing = false;
    private bool triggered = false;
    private Renderer rend;
    
    private Vector3 startPos;

    void Start()
    {
        rend = GetComponent<Renderer>();
        startPos = transform.position;
    }

    void Update()
    {
        if (gazing && !triggered)
        {
            timer += Time.deltaTime;
            if (timer >= gazeTime)
            {
                triggered = true;
                rend.material.color = Color.red;
                
                uiManager.ShowMessage("Magic Ball already launch!!!");
            }
        }

        if (triggered)
        {
            transform.position = startPos +
                Vector3.up * Mathf.Sin(Time.time * 2f) * 0.5f;
        }
    }

    public void OnPointerEnter() => gazing = true;

    public void OnPointerExit()
    {
        gazing = false;
        timer = 0f;
    }
}
